"""Tests for isolated CLI command flags, env stripping, Codex auth snapshot, and call budget."""

from __future__ import annotations

import base64
import json
import time
from datetime import UTC
from pathlib import Path

import pytest

from yearwheel.brain import claude_cli, codex_cli, gemini_cli
from yearwheel.brain.base import BrainError, BrainRequest, BrainResult, ProviderStatus
from yearwheel.brain.router import BrainRouter, is_within_quiet_hours
from yearwheel.secrets import MemorySecretBackend, SecretStore
from yearwheel.storage.db import Database
from yearwheel.storage.repositories import settings as settings_repo


def test_claude_cli_command_and_env_isolation() -> None:
    cmd = claude_cli.build_command("/usr/local/bin/claude", model="claude-sonnet-4-5")
    for flag in claude_cli.REQUIRED_FLAGS:
        assert flag in cmd
    assert "--tools" in cmd and cmd[cmd.index("--tools") + 1] == ""

    env = claude_cli.build_isolated_env(
        "/tmp/isolated",
        base={
            "PATH": "/usr/bin",
            "CLAUDECODE": "1",
            "CLAUDE_PROJECT_DIR": "/secret/repo",
            "ANTHROPIC_API_KEY": "sk-ant-should-be-stripped",
        },
    )
    assert "CLAUDECODE" not in env
    assert "CLAUDE_PROJECT_DIR" not in env
    assert "ANTHROPIC_API_KEY" not in env
    assert env["CLAUDE_CODE_SAFE_MODE"] == "1"
    assert env["PWD"] == "/tmp/isolated"


def test_codex_access_snapshot_strips_refresh_token_and_api_keys(tmp_path: Path) -> None:
    header = base64.urlsafe_b64encode(b'{"alg":"RS256"}').decode().rstrip("=")
    payload = (
        base64.urlsafe_b64encode(json.dumps({"exp": int(time.time()) + 7200}).encode())
        .decode()
        .rstrip("=")
    )
    fake_jwt = f"{header}.{payload}.sig"

    auth_file = tmp_path / "auth.json"
    auth_file.write_text(
        json.dumps(
            {
                "auth_mode": "chatgpt",
                "tokens": {
                    "access_token": fake_jwt,
                    "id_token": "id-123",
                    "refresh_token": "super-secret-refresh-token",
                },
            }
        ),
        encoding="utf-8",
    )

    snapshot = codex_cli.build_access_only_auth(auth_file)
    tokens = snapshot["tokens"]
    assert isinstance(tokens, dict)
    assert tokens["refresh_token"] == ""
    assert snapshot["OPENAI_API_KEY"] is None

    env = codex_cli.build_isolated_env(
        "/tmp/root",
        "/tmp/root/codex-home",
        base={"PATH": "/usr/bin", "OPENAI_API_KEY": "sk-should-drop", "CODEX_API_KEY": "drop"},
    )
    assert "OPENAI_API_KEY" not in env
    assert "CODEX_API_KEY" not in env
    assert env["CODEX_HOME"] == "/tmp/root/codex-home"


def test_gemini_cli_env_strips_api_keys_in_subscription_mode() -> None:
    env = gemini_cli.build_isolated_env(
        "/tmp/g",
        base={"PATH": "/usr/bin", "GEMINI_API_KEY": "drop", "GOOGLE_API_KEY": "drop"},
    )
    assert "GEMINI_API_KEY" not in env
    assert "GOOGLE_API_KEY" not in env
    cmd = gemini_cli.build_command("/usr/local/bin/gemini")
    assert "--output-format" in cmd and "json" in cmd


class _FakeProvider:
    id = "fake"
    label = "Fake"
    kind = "subscription_cli"

    def health_check(self) -> ProviderStatus:
        return ProviderStatus(self.id, self.label, self.kind, True, "OK")

    async def complete(self, req: BrainRequest) -> BrainResult:
        return BrainResult(text="Ready!", provider=self.id, model="fake-1", duration_ms=12)


@pytest.mark.asyncio
async def test_brain_router_enforces_daily_call_cap(db: Database) -> None:
    with db.session() as conn:
        settings_repo.update_profile(conn, brain_provider="fake", daily_call_cap=2)

    store = SecretStore(backend=MemorySecretBackend(), env={})
    router = BrainRouter(db, store, providers={"fake": _FakeProvider()})
    req = BrainRequest(system_prompt="sys", user_prompt="hi")

    r1 = await router.complete(req)
    r2 = await router.complete(req)
    assert r1.text == "Ready!" and r2.text == "Ready!"

    with pytest.raises(BrainError, match="Daily AI call cap"):
        await router.complete(req)


def test_quiet_hours_overnight_window() -> None:
    from datetime import datetime

    late_night = datetime(2027, 6, 15, 23, 15, tzinfo=UTC)
    early_morning = datetime(2027, 6, 15, 6, 30, tzinfo=UTC)
    midday = datetime(2027, 6, 15, 14, 0, tzinfo=UTC)

    assert is_within_quiet_hours("22:00", "07:00", now=late_night) is True
    assert is_within_quiet_hours("22:00", "07:00", now=early_morning) is True
    assert is_within_quiet_hours("22:00", "07:00", now=midday) is False
