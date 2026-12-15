"""Brain Router: provider selection, daily call cap guard, and usage logging."""

from __future__ import annotations

import sqlite3
from datetime import datetime

from yearwheel.brain.api_providers import (
    AnthropicApiProvider,
    GeminiApiProvider,
    OpenAiApiProvider,
)
from yearwheel.brain.base import (
    BrainError,
    BrainProvider,
    BrainRequest,
    BrainResult,
    ProviderStatus,
)
from yearwheel.brain.claude_cli import ClaudeCliProvider
from yearwheel.brain.codex_cli import CodexCliProvider
from yearwheel.brain.gemini_cli import GeminiCliProvider
from yearwheel.config import local_today, resolve_tz, utc_now_iso
from yearwheel.secrets import SecretStore
from yearwheel.storage.db import Database
from yearwheel.storage.repositories import settings as settings_repo


def is_within_quiet_hours(
    start_hhmm: str, end_hhmm: str, *, tz_name: str = "UTC", now: datetime | None = None
) -> bool:
    """Return True if local wall-clock time falls inside ``[start_hhmm, end_hhmm)``."""
    current = now or datetime.now(resolve_tz(tz_name))
    cur_mins = current.hour * 60 + current.minute
    try:
        sh, sm = (int(p) for p in start_hhmm.split(":"))
        eh, em = (int(p) for p in end_hhmm.split(":"))
    except ValueError:
        return False
    start_m = sh * 60 + sm
    end_m = eh * 60 + em
    if start_m <= end_m:
        return start_m <= cur_mins < end_m
    return cur_mins >= start_m or cur_mins < end_m


def count_calls_today(conn: sqlite3.Connection, *, tz_name: str = "UTC") -> int:
    today_prefix = local_today(tz_name).isoformat()
    row = conn.execute(
        "SELECT COUNT(*) AS cnt FROM brain_usage_log WHERE created_at LIKE ? AND status = 'ok'",
        (f"{today_prefix}%",),
    ).fetchone()
    return int(row["cnt"]) if row else 0


class BrainRouter:
    """Dispatches AI calls to the active provider while enforcing daily call budgets."""

    def __init__(
        self,
        db: Database,
        secrets: SecretStore,
        *,
        providers: dict[str, BrainProvider] | None = None,
    ) -> None:
        self._db = db
        self._secrets = secrets
        self._providers: dict[str, BrainProvider] = (
            providers
            if providers is not None
            else {
                "claude_cli": ClaudeCliProvider(),
                "codex_cli": CodexCliProvider(),
                "gemini_cli": GeminiCliProvider(),
                "anthropic_api": AnthropicApiProvider(secrets),
                "openai_api": OpenAiApiProvider(secrets),
                "gemini_api": GeminiApiProvider(secrets),
            }
        )

    def provider_ids(self) -> list[str]:
        return list(self._providers)

    def all_statuses(self) -> list[ProviderStatus]:
        return [p.health_check() for p in self._providers.values()]

    def get_provider(self, provider_id: str) -> BrainProvider:
        if provider_id not in self._providers:
            raise BrainError(f"Unknown AI provider: {provider_id!r}", kind="setup")
        return self._providers[provider_id]

    async def complete(
        self, req: BrainRequest, *, provider_override: str | None = None
    ) -> BrainResult:
        with self._db.session() as conn:
            profile = settings_repo.get_profile(conn)
            used_today = count_calls_today(conn, tz_name=profile.timezone)
            if used_today >= profile.daily_call_cap:
                raise BrainError(
                    f"Daily AI call cap reached ({used_today}/{profile.daily_call_cap}). "
                    "Raise daily_call_cap in Settings if needed.",
                    kind="budget",
                )
            chosen_id = provider_override or profile.brain_provider
            chosen_model = req.model or profile.brain_model

        provider = self.get_provider(chosen_id)
        effective_req = BrainRequest(
            system_prompt=req.system_prompt,
            user_prompt=req.user_prompt,
            model=chosen_model,
            purpose=req.purpose,
            timeout_seconds=req.timeout_seconds,
        )

        try:
            result = await provider.complete(effective_req)
            status = "ok"
            with self._db.session() as conn:
                conn.execute(
                    """
                    INSERT INTO brain_usage_log
                        (provider, model, purpose, input_tokens, output_tokens, duration_ms, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        result.provider,
                        result.model,
                        req.purpose,
                        result.input_tokens,
                        result.output_tokens,
                        result.duration_ms,
                        status,
                        utc_now_iso(),
                    ),
                )
            return result
        except BrainError:
            with self._db.session() as conn:
                conn.execute(
                    """
                    INSERT INTO brain_usage_log
                        (provider, model, purpose, input_tokens, output_tokens, duration_ms, status, created_at)
                    VALUES (?, ?, ?, NULL, NULL, 0, 'error', ?)
                    """,
                    (chosen_id, chosen_model, req.purpose, utc_now_iso()),
                )
            raise
