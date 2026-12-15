"""Tests for Telegram pairing, chat_id security, undo, voice fallback, and adaptive scheduler."""

from __future__ import annotations

import json
from datetime import UTC, datetime

import httpx
import pytest

from yearwheel.brain.base import BrainRequest, BrainResult, ProviderStatus
from yearwheel.brain.router import BrainRouter
from yearwheel.coach.engine import CoachEngine
from yearwheel.config import local_today
from yearwheel.secrets import MemorySecretBackend, SecretStore
from yearwheel.services.scheduler_service import (
    CheckinScheduler,
    ScheduleRecord,
    is_fresh_start_landmark,
    is_schedule_due,
)
from yearwheel.storage.db import Database
from yearwheel.storage.repositories import planner as planner_repo
from yearwheel.storage.repositories import settings as settings_repo
from yearwheel.telegram.bot import TelegramBotBridge
from yearwheel.telegram.pairing import PairingManager
from yearwheel.telegram.voice import clean_for_speech


class _MockBrain:
    id = "mock"
    label = "Mock"
    kind = "subscription_cli"

    def __init__(self, reply_json: str) -> None:
        self._reply = reply_json

    def health_check(self) -> ProviderStatus:
        return ProviderStatus(self.id, self.label, self.kind, True, "OK")

    async def complete(self, req: BrainRequest) -> BrainResult:
        return BrainResult(text=self._reply, provider=self.id, model="mock-1", duration_ms=10)


def _mock_tg_transport(sent_messages: list[dict[str, object]]) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/sendMessage"):
            sent_messages.append(json.loads(request.content.decode("utf-8")))
            return httpx.Response(200, json={"ok": True, "result": {"message_id": 1}})
        if request.url.path.endswith("/answerCallbackQuery"):
            return httpx.Response(200, json={"ok": True, "result": True})
        return httpx.Response(200, json={"ok": True, "result": {}})

    return httpx.MockTransport(handler)


@pytest.mark.asyncio
async def test_telegram_pairing_security_checkoff_and_undo(db: Database) -> None:
    sent: list[dict[str, object]] = []
    store = SecretStore(backend=MemorySecretBackend(), env={})
    store.set("telegram_bot_token", "123456:FAKE_TOKEN")

    today_str = local_today("UTC").isoformat()
    with db.session() as conn:
        settings_repo.update_profile(conn, brain_provider="mock", onboarding_status="completed")
        task = planner_repo.create_task(
            conn, task_date=today_str, section="midday", title="Strength session"
        )

    reply_payload = json.dumps(
        {
            "reply": "Nice work hitting your strength session!",
            "actions": {"complete_task_ids": [task.id]},
            "proposal": None,
        }
    )
    router = BrainRouter(db, store, providers={"mock": _MockBrain(reply_payload)})
    engine = CoachEngine(db, router)
    pairing = PairingManager()
    bridge = TelegramBotBridge(db, store, engine, pairing, transport=_mock_tg_transport(sent))

    # 1. Start pairing and pair legit chat_id 999
    pending = pairing.start_pairing("yearwheel_test_bot")
    await bridge.process_update(
        {"message": {"chat": {"id": 999}, "text": f"/start {pending.code}"}}
    )
    with db.session() as conn:
        assert settings_repo.get_profile(conn).telegram_chat_id == "999"

    # 2. Unpaired stranger chat_id 777 is strictly ignored
    before_count = len(sent)
    await bridge.process_update({"message": {"chat": {"id": 777}, "text": "Show me my goals"}})
    assert len(sent) == before_count

    # 3. Paired user checks off task via natural language, then replies 'undo'
    await bridge.process_update(
        {"message": {"chat": {"id": 999}, "text": "Just did my gym session"}}
    )
    with db.session() as conn:
        t = planner_repo.list_tasks_for_date(conn, today_str)[0]
        assert t.is_completed is True
    assert "Checked off: Strength session" in str(sent[-1]["text"])

    await bridge.process_update({"message": {"chat": {"id": 999}, "text": "undo"}})
    with db.session() as conn:
        t = planner_repo.list_tasks_for_date(conn, today_str)[0]
        assert t.is_completed is False
    assert "Reopened: Strength session" in str(sent[-1]["text"])


@pytest.mark.asyncio
async def test_telegram_grace_pass_callback(db: Database) -> None:
    sent: list[dict[str, object]] = []
    store = SecretStore(backend=MemorySecretBackend(), env={})
    store.set("telegram_bot_token", "123456:FAKE_TOKEN")
    with db.session() as conn:
        settings_repo.update_profile(conn, telegram_chat_id="999")

    router = BrainRouter(db, store, providers={})
    bridge = TelegramBotBridge(
        db, store, CoachEngine(db, router), PairingManager(), transport=_mock_tg_transport(sent)
    )

    await bridge.process_update(
        {
            "callback_query": {
                "id": "cb-1",
                "data": "grace:apply",
                "message": {"chat": {"id": 999}},
            }
        }
    )
    assert "1 left this month" in str(sent[-1]["text"])


def test_clean_for_speech_strips_markdown_and_caps_words() -> None:
    raw = "**Great job!** Check [this](https://example.com) " + "word " * 140
    cleaned = clean_for_speech(raw, max_words=50)
    assert "**" not in cleaned
    assert "https://" not in cleaned
    assert len(cleaned.split()) <= 50


def test_catchup_window_and_fresh_start_landmarks() -> None:
    sched = ScheduleRecord(1, "daily_morning", True, "telegram", "08:00", None, None, None)
    # 10:30 AM (2.5h after 08:00) -> inside 6h catch-up window
    assert is_schedule_due(sched, datetime(2027, 6, 15, 10, 30, tzinfo=UTC)) is True
    # 16:30 PM (8.5h after 08:00) -> stale, outside 6h window, skipped cleanly
    assert is_schedule_due(sched, datetime(2027, 6, 15, 16, 30, tzinfo=UTC)) is False

    # Monday Jun 14, 2027 -> Fresh Start; Tuesday Jun 15 -> False; Jul 1 -> Fresh Start
    assert is_fresh_start_landmark(datetime(2027, 6, 14, 8, 30, tzinfo=UTC)) is True
    assert is_fresh_start_landmark(datetime(2027, 6, 15, 8, 30, tzinfo=UTC)) is False
    assert is_fresh_start_landmark(datetime(2027, 7, 1, 8, 30, tzinfo=UTC)) is True


@pytest.mark.asyncio
async def test_scheduler_downshifts_after_three_missed_pings_and_resumes_monday(
    db: Database,
) -> None:
    sent: list[dict[str, object]] = []
    store = SecretStore(backend=MemorySecretBackend(), env={})
    store.set("telegram_bot_token", "123456:FAKE_TOKEN")

    with db.session() as conn:
        settings_repo.update_profile(
            conn,
            telegram_chat_id="999",
            timezone="UTC",
            missed_pings_count=3,
            cadence_state="normal",
        )

    router = BrainRouter(db, store, providers={})
    bridge = TelegramBotBridge(
        db, store, CoachEngine(db, router), PairingManager(), transport=_mock_tg_transport(sent)
    )
    scheduler = CheckinScheduler(db, bridge)

    # Tuesday 08:30 UTC -> 3 missed pings triggers graceful downshift notice
    tuesday = datetime(2027, 6, 15, 8, 30, tzinfo=UTC)
    fired = await scheduler.tick(now_utc=tuesday)
    assert "downshifted" in fired
    with db.session() as conn:
        assert settings_repo.get_profile(conn).cadence_state == "downshifted"

    # Wednesday 08:30 UTC -> stays quiet (no nagging!)
    wednesday = datetime(2027, 6, 16, 8, 30, tzinfo=UTC)
    fired_wed = await scheduler.tick(now_utc=wednesday)
    assert fired_wed == []

    # Monday 08:30 UTC -> triggers warm Fresh Start re-entry!
    monday = datetime(2027, 6, 21, 8, 30, tzinfo=UTC)
    fired_mon = await scheduler.tick(now_utc=monday)
    assert "fresh_start" in fired_mon
    assert "clean slate" in str(sent[-1]["text"]).lower()
