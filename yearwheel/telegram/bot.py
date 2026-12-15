"""Zero-tunnel Telegram Bot API client using outbound HTTPS long polling.

No webhooks, no ngrok, no static IP, and no port forwarding required.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import httpx

from yearwheel.brain.base import BrainError
from yearwheel.coach.engine import CoachEngine
from yearwheel.config import local_today
from yearwheel.secrets import SecretStore
from yearwheel.services import planner_service, proposal_service
from yearwheel.storage.db import Database
from yearwheel.storage.repositories import planner as planner_repo
from yearwheel.storage.repositories import settings as settings_repo
from yearwheel.telegram.formatter import format_action_footer, proposal_keyboard
from yearwheel.telegram.pairing import PairingManager
from yearwheel.telegram.voice import synthesize_voice

logger = logging.getLogger("yearwheel.telegram")


class TelegramBotBridge:
    """Async long-polling Telegram bridge bound to a single paired user chat_id."""

    def __init__(
        self,
        db: Database,
        secrets: SecretStore,
        coach: CoachEngine,
        pairing: PairingManager,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self._db = db
        self._secrets = secrets
        self._coach = coach
        self._pairing = pairing
        self._transport = transport
        self._offset: int = 0
        self._last_completed_ids: list[int] = []
        self._stop_event = asyncio.Event()

    def _client(self, timeout: float = 35.0) -> httpx.AsyncClient:
        extra: dict[str, Any] = {"transport": self._transport} if self._transport else {}
        return httpx.AsyncClient(timeout=timeout, **extra)

    def _api_url(self, token: str, method: str) -> str:
        return f"https://api.telegram.org/bot{token}/{method}"

    async def get_me(self, token: str | None = None) -> dict[str, object]:
        bot_token = token or self._secrets.get("telegram_bot_token")
        if not bot_token:
            raise ValueError("Telegram Bot Token is not configured in OS Keychain.")
        async with self._client(timeout=15.0) as client:
            resp = await client.get(self._api_url(bot_token, "getMe"))
        data = resp.json()
        if resp.status_code != 200 or not data.get("ok"):
            raise ValueError(
                "Telegram rejected this bot token. Double-check the token from @BotFather."
            )
        result = data.get("result", {})
        return result if isinstance(result, dict) else {}

    async def send_text(
        self,
        chat_id: str,
        text: str,
        *,
        reply_markup: dict[str, object] | None = None,
    ) -> bool:
        token = self._secrets.get("telegram_bot_token")
        if not token:
            return False
        payload: dict[str, object] = {"chat_id": chat_id, "text": text}
        if reply_markup:
            payload["reply_markup"] = reply_markup
        async with self._client(timeout=15.0) as client:
            resp = await client.post(self._api_url(token, "sendMessage"), json=payload)
        return resp.status_code == 200

    async def send_checkin(
        self,
        chat_id: str,
        text: str,
        *,
        trigger_kind: str,
        reply_markup: dict[str, object] | None = None,
    ) -> str:
        """Deliver a scheduled check-in as text, native voice memo, or both.

        Returns delivery mode used: 'voice', 'voice_and_text', 'text', or 'failed'.
        """
        token = self._secrets.get("telegram_bot_token")
        if not token:
            return "failed"

        with self._db.session() as conn:
            profile = settings_repo.get_profile(conn)
            voice_mode = profile.voice_mode
            voice_provider = profile.voice_provider
            voice_id = profile.voice_id
            triggers = set(profile.voice_triggers)

        wants_voice = voice_mode in ("voice_only", "voice_and_text") and (
            trigger_kind in triggers or trigger_kind == "test"
        )

        if wants_voice:
            audio = await synthesize_voice(
                text,
                provider=voice_provider,
                secrets=self._secrets,
                voice_id=voice_id,
            )
            if audio is not None:
                data_fields: dict[str, str] = {"chat_id": chat_id}
                if voice_mode == "voice_and_text":
                    data_fields["caption"] = text[:900]
                async with self._client(timeout=25.0) as client:
                    resp = await client.post(
                        self._api_url(token, "sendVoice"),
                        data=data_fields,
                        files={"voice": (audio.filename, audio.data, audio.mime_type)},
                    )
                if resp.status_code == 200:
                    if reply_markup:
                        await self.send_text(chat_id, "Quick options:", reply_markup=reply_markup)
                    return voice_mode

        # Graceful fallback to plain text so check-ins never drop.
        ok = await self.send_text(chat_id, text, reply_markup=reply_markup)
        return "text" if ok else "failed"

    async def process_update(self, update: dict[str, Any]) -> None:
        """Process a single Telegram update (message or inline button callback)."""
        if "callback_query" in update and isinstance(update["callback_query"], dict):
            await self._handle_callback(update["callback_query"])
            return

        message = update.get("message")
        if not isinstance(message, dict):
            return
        chat = message.get("chat")
        text = str(message.get("text") or "").strip()
        if not isinstance(chat, dict) or not text:
            return
        chat_id = str(chat.get("id", ""))
        if not chat_id:
            return

        # 1. Handle pairing command: /start YW-XXXXX
        if text.lower().startswith("/start"):
            parts = text.split(maxsplit=1)
            code = parts[1].strip() if len(parts) > 1 else ""
            if code and self._pairing.verify_and_consume(code):
                with self._db.session() as conn:
                    settings_repo.update_profile(conn, telegram_chat_id=chat_id)
                await self.send_text(
                    chat_id,
                    "✓ Connected to Yearwheel! You can reply here anytime to check off tasks, "
                    "ask your coach for perspective, or receive your scheduled check-ins.",
                )
                return
            await self.send_text(
                chat_id,
                "To connect this bot to Yearwheel, open Settings → Telegram in your local "
                "Yearwheel dashboard and tap the pairing link.",
            )
            return

        # 2. Enforce strict paired chat_id allowlist.
        with self._db.session() as conn:
            profile = settings_repo.get_profile(conn)
            paired_chat_id = profile.telegram_chat_id
            tz_name = profile.timezone

        if not paired_chat_id or chat_id != paired_chat_id:
            logger.warning("Ignored Telegram message from unpaired chat_id.")
            return

        # 3. Fast local undo command for last Telegram daily task check-off.
        if text.lower() == "undo":
            if not self._last_completed_ids:
                await self.send_text(chat_id, "Nothing recent to undo.")
                return
            reverted: list[str] = []
            with self._db.session() as conn:
                for tid in self._last_completed_ids:
                    t = planner_repo.toggle_task(conn, tid, False)
                    if t is not None:
                        reverted.append(t.title)
            self._last_completed_ids = []
            await self.send_text(
                chat_id,
                "↩ Reopened: " + ", ".join(reverted) if reverted else "Nothing to reopen.",
            )
            return

        # 4. Route through unified CoachEngine (executes safe daily actions + creates proposals).
        before_done_ids: set[int] = set()
        today_str = local_today(tz_name).isoformat()
        with self._db.session() as conn:
            before_done_ids = {
                t.id for t in planner_repo.list_tasks_for_date(conn, today_str) if t.is_completed
            }

        try:
            turn = await self._coach.handle_message(
                user_text=text,
                channel="telegram",
                thread_kind="coach",
            )
        except BrainError as exc:
            await self.send_text(chat_id, f"Coach is temporarily unavailable: {exc}")
            return

        with self._db.session() as conn:
            after_done_ids = {
                t.id for t in planner_repo.list_tasks_for_date(conn, today_str) if t.is_completed
            }
        newly_done = sorted(after_done_ids - before_done_ids)
        if newly_done:
            self._last_completed_ids = newly_done

        reply_text = turn.assistant_message.content + format_action_footer(turn.executed)
        markup = proposal_keyboard(turn.proposal) if turn.proposal else None
        await self.send_text(chat_id, reply_text, reply_markup=markup)

    async def _handle_callback(self, callback: dict[str, Any]) -> None:
        cb_id = str(callback.get("id", ""))
        cb_data = str(callback.get("data", ""))
        msg = callback.get("message")
        chat_id = str(msg.get("chat", {}).get("id", "")) if isinstance(msg, dict) else ""

        with self._db.session() as conn:
            paired = settings_repo.get_profile(conn).telegram_chat_id
        if not paired or chat_id != paired:
            return

        reply_note = "Done."
        if cb_data.startswith("proposal:apply:"):
            pid = int(cb_data.split(":")[-1])
            try:
                with self._db.session() as conn:
                    applied = proposal_service.apply_proposal(conn, pid)
                reply_note = f"✓ Applied: {applied.summary}"
            except ValueError as exc:
                reply_note = str(exc)
        elif cb_data.startswith("proposal:dismiss:"):
            pid = int(cb_data.split(":")[-1])
            try:
                with self._db.session() as conn:
                    proposal_service.dismiss_proposal(conn, pid)
                reply_note = "Dismissed proposal."
            except ValueError as exc:
                reply_note = str(exc)
        elif cb_data == "grace:apply":
            try:
                with self._db.session() as conn:
                    status = planner_service.apply_grace_pass(conn, note="Applied via Telegram")
                reply_note = (
                    f"🛡 Today protected with 1 Grace Pass ({status.remaining} left this month). "
                    "Rest up and reset fresh tomorrow."
                )
            except ValueError as exc:
                reply_note = str(exc)

        token = self._secrets.get("telegram_bot_token")
        if token and cb_id:
            async with self._client(timeout=10.0) as client:
                await client.post(
                    self._api_url(token, "answerCallbackQuery"),
                    json={"callback_query_id": cb_id, "text": reply_note[:180]},
                )
        await self.send_text(chat_id, reply_note)

    async def poll_once(self) -> int:
        """Run one long-polling cycle and process any incoming updates."""
        token = self._secrets.get("telegram_bot_token")
        if not token:
            return 0
        async with self._client(timeout=35.0) as client:
            resp = await client.get(
                self._api_url(token, "getUpdates"),
                params={"offset": self._offset, "timeout": 25},
            )
        if resp.status_code != 200:
            return 0
        payload = resp.json()
        updates = payload.get("result", []) if isinstance(payload, dict) else []
        processed = 0
        for upd in updates:
            if not isinstance(upd, dict):
                continue
            uid = int(upd.get("update_id", 0))
            self._offset = max(self._offset, uid + 1)
            await self.process_update(upd)
            processed += 1
        return processed

    async def run_forever(self) -> None:
        """Background polling loop managed by FastAPI lifespan."""
        while not self._stop_event.is_set():
            if not self._secrets.get("telegram_bot_token"):
                try:
                    await asyncio.wait_for(self._stop_event.wait(), timeout=5.0)
                except TimeoutError:
                    continue
                break
            try:
                await self.poll_once()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.warning("Telegram polling error (%s); retrying shortly.", type(exc).__name__)
                try:
                    await asyncio.wait_for(self._stop_event.wait(), timeout=5.0)
                except TimeoutError:
                    continue

    def stop(self) -> None:
        self._stop_event.set()
