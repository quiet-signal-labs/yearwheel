"""Settings, OS Keychain secrets, session auth, and Brain provider test endpoints."""

from __future__ import annotations

import hmac
import json
from dataclasses import asdict
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from yearwheel.auth import SESSION_COOKIE_NAME, require_dashboard_auth
from yearwheel.brain.base import BrainError, BrainRequest
from yearwheel.brain.router import BrainRouter, count_calls_today
from yearwheel.mcp import connect as mcp_connect
from yearwheel.secrets import SECRET_ENV_MAP, SecretStore, SecretStoreError
from yearwheel.services import scheduler_service
from yearwheel.storage.db import Database
from yearwheel.storage.repositories import settings as settings_repo
from yearwheel.telegram.bot import TelegramBotBridge
from yearwheel.telegram.pairing import PairingManager

router = APIRouter(tags=["settings"])


class SessionLoginRequest(BaseModel):
    token: str = Field(..., min_length=16)


class UpdateSettingsRequest(BaseModel):
    display_name: str | None = None
    timezone: str | None = None
    challenge_title: str | None = None
    brain_provider: (
        Literal[
            "claude_cli",
            "codex_cli",
            "gemini_cli",
            "anthropic_api",
            "openai_api",
            "gemini_api",
        ]
        | None
    ) = None
    brain_model: str | None = None
    daily_call_cap: int | None = Field(default=None, ge=1, le=500)
    quiet_hours_start: str | None = None
    quiet_hours_end: str | None = None
    coach_tone: Literal["warm_mentor", "direct_accountability", "calm_stoic"] | None = None
    voice_mode: Literal["off", "voice_and_text", "voice_only"] | None = None
    voice_provider: Literal["local_kokoro", "openai_tts", "elevenlabs"] | None = None
    voice_id: str | None = None
    voice_triggers: list[str] | None = None
    monthly_grace_quota: int | None = Field(default=None, ge=0, le=10)


class SaveSecretRequest(BaseModel):
    value: str = Field(..., min_length=1, max_length=512)


class TestBrainRequest(BaseModel):
    provider: str | None = None


class UpdateScheduleRequest(BaseModel):
    enabled: bool | None = None
    time_local: str | None = None
    day_of_week: int | None = Field(default=None, ge=0, le=6)
    day_of_month: int | None = Field(default=None, ge=1, le=28)


def _db(request: Request) -> Database:
    db: Database = request.app.state.db
    return db


def _secrets(request: Request) -> SecretStore:
    store: SecretStore = request.app.state.secrets
    return store


def _brain(request: Request) -> BrainRouter:
    router_obj: BrainRouter = request.app.state.brain
    return router_obj


def _telegram(request: Request) -> TelegramBotBridge:
    bridge: TelegramBotBridge = request.app.state.telegram
    return bridge


def _pairing(request: Request) -> PairingManager:
    mgr: PairingManager = request.app.state.pairing
    return mgr


@router.post("/api/auth/session")
def exchange_session_cookie(
    payload: SessionLoginRequest, request: Request, response: Response
) -> dict[str, object]:
    """Exchange the loopback dashboard token for an HttpOnly SameSite=Strict cookie."""
    expected: str | None = getattr(request.app.state, "dashboard_token", None)
    if not expected or not hmac.compare_digest(payload.token.strip(), expected):
        raise HTTPException(status_code=401, detail="Invalid dashboard token.")
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=expected,
        httponly=True,
        samesite="strict",
        secure=False,  # Loopback HTTP
        path="/",
    )
    return {"authenticated": True}


@router.get("/api/settings", dependencies=[Depends(require_dashboard_auth)])
def get_settings(request: Request) -> dict[str, object]:
    with _db(request).session() as conn:
        profile = settings_repo.get_profile(conn)
        calls_today = count_calls_today(conn, tz_name=profile.timezone)
        schedules = scheduler_service.list_schedules(conn)

    store = _secrets(request)
    brain = _brain(request)
    pending_pair = _pairing(request).current()
    return {
        "profile": asdict(profile),
        "calls_today": calls_today,
        "keychain_available": store.keychain_available(),
        "secrets": store.all_statuses(),
        "providers": [asdict(s) for s in brain.all_statuses()],
        "schedules": [asdict(s) for s in schedules],
        "mcp_clients": [asdict(c) for c in mcp_connect.list_client_statuses()],
        "pending_pairing": (
            {
                "code": pending_pair.code,
                "bot_username": pending_pair.bot_username,
                "deep_link": f"https://t.me/{pending_pair.bot_username}?start={pending_pair.code}",
            }
            if pending_pair
            else None
        ),
    }


@router.patch("/api/settings", dependencies=[Depends(require_dashboard_auth)])
def patch_settings(payload: UpdateSettingsRequest, request: Request) -> dict[str, object]:
    updates = payload.model_dump(exclude_none=True)
    if "voice_triggers" in updates:
        triggers = updates.pop("voice_triggers")
        updates["voice_triggers_json"] = json.dumps(triggers)
    with _db(request).session() as conn:
        settings_repo.update_profile(conn, **updates)
    return get_settings(request)


@router.put("/api/settings/secrets/{ref}", dependencies=[Depends(require_dashboard_auth)])
def put_secret(ref: str, payload: SaveSecretRequest, request: Request) -> dict[str, object]:
    if ref not in SECRET_ENV_MAP:
        raise HTTPException(status_code=404, detail=f"Unknown secret key: {ref}")
    store = _secrets(request)
    try:
        store.set(ref, payload.value)
    except (ValueError, SecretStoreError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return {
        "secret": store.status_for(ref),
        "providers": [asdict(s) for s in _brain(request).all_statuses()],
    }


@router.delete("/api/settings/secrets/{ref}", dependencies=[Depends(require_dashboard_auth)])
def delete_secret(ref: str, request: Request) -> dict[str, object]:
    if ref not in SECRET_ENV_MAP:
        raise HTTPException(status_code=404, detail=f"Unknown secret key: {ref}")
    store = _secrets(request)
    store.delete(ref)
    return {
        "secret": store.status_for(ref),
        "providers": [asdict(s) for s in _brain(request).all_statuses()],
    }


@router.post("/api/settings/brain/test", dependencies=[Depends(require_dashboard_auth)])
async def test_brain(payload: TestBrainRequest, request: Request) -> dict[str, object]:
    brain = _brain(request)
    try:
        result = await brain.complete(
            BrainRequest(
                system_prompt="You are Yearwheel's connection check. Reply in under 10 words.",
                user_prompt="Confirm you are ready to coach my 1-year challenge.",
                purpose="health_test",
                timeout_seconds=45.0,
            ),
            provider_override=payload.provider,
        )
        return {
            "ok": True,
            "provider": result.provider,
            "model": result.model,
            "duration_ms": result.duration_ms,
            "reply": result.text,
        }
    except BrainError as exc:
        return {
            "ok": False,
            "kind": exc.kind,
            "error": str(exc),
        }


@router.post("/api/settings/telegram/pair", dependencies=[Depends(require_dashboard_auth)])
async def start_telegram_pairing(request: Request) -> dict[str, object]:
    """Validate the stored Telegram Bot Token and generate a one-time pairing deep link."""
    try:
        me = await _telegram(request).get_me()
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    username = str(me.get("username") or "").strip()
    if not username:
        raise HTTPException(status_code=422, detail="Telegram bot has no username.")
    pending = _pairing(request).start_pairing(username)
    return {
        "bot_username": pending.bot_username,
        "code": pending.code,
        "deep_link": f"https://t.me/{pending.bot_username}?start={pending.code}",
    }


@router.post("/api/settings/telegram/unpair", dependencies=[Depends(require_dashboard_auth)])
def unpair_telegram(request: Request) -> dict[str, object]:
    with _db(request).session() as conn:
        settings_repo.update_profile(conn, telegram_chat_id=None)
    return {"paired": False}


@router.post("/api/settings/telegram/test", dependencies=[Depends(require_dashboard_auth)])
async def send_telegram_test(request: Request) -> dict[str, object]:
    with _db(request).session() as conn:
        profile = settings_repo.get_profile(conn)
        chat_id = profile.telegram_chat_id
    if not chat_id:
        raise HTTPException(status_code=422, detail="Pair your Telegram account first.")
    mode = await _telegram(request).send_checkin(
        chat_id,
        "Hey from Yearwheel! Your local coach connection is live. Reply anytime when you finish a habit today.",
        trigger_kind="test",
    )
    return {"ok": mode != "failed", "delivery_mode": mode}


@router.patch("/api/settings/schedules/{kind}", dependencies=[Depends(require_dashboard_auth)])
def patch_schedule(
    kind: str, payload: UpdateScheduleRequest, request: Request
) -> dict[str, object]:
    with _db(request).session() as conn:
        updated = scheduler_service.update_schedule(
            conn,
            kind,
            enabled=payload.enabled,
            time_local=payload.time_local,
            day_of_week=payload.day_of_week,
            day_of_month=payload.day_of_month,
        )
        if updated is None:
            raise HTTPException(status_code=404, detail=f"Unknown schedule kind: {kind}")
        return asdict(updated)


@router.post(
    "/api/settings/mcp/connect/{client_id}", dependencies=[Depends(require_dashboard_auth)]
)
def connect_mcp_client(client_id: str) -> dict[str, object]:
    try:
        updated = mcp_connect.connect_client(client_id)
        return {"client": asdict(updated)}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.delete(
    "/api/settings/mcp/connect/{client_id}", dependencies=[Depends(require_dashboard_auth)]
)
def disconnect_mcp_client(client_id: str) -> dict[str, object]:
    try:
        updated = mcp_connect.disconnect_client(client_id)
        return {"client": asdict(updated)}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
