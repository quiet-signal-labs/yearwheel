"""One-time Telegram pairing code manager and private chat_id enforcement.

Security Invariant:
A Yearwheel bot only ever converses with ONE paired ``telegram_chat_id``.
Pairing requires a short-lived random code generated from the authenticated
local Dashboard, sent via ``/start YW-XXXX``. Messages from any other Telegram
user are silently refused so personal life data can never leak.
"""

from __future__ import annotations

import secrets
import time
from dataclasses import dataclass

PAIRING_TTL_SECONDS = 15 * 60


@dataclass(frozen=True)
class PendingPairing:
    code: str
    expires_at: float
    bot_username: str


class PairingManager:
    """In-memory single-use pairing code store with strict expiry."""

    def __init__(self, *, ttl_seconds: int = PAIRING_TTL_SECONDS) -> None:
        self._ttl = ttl_seconds
        self._pending: PendingPairing | None = None

    def start_pairing(self, bot_username: str, *, now: float | None = None) -> PendingPairing:
        ts = time.time() if now is None else now
        alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
        suffix = "".join(secrets.choice(alphabet) for _ in range(5))
        code = f"YW-{suffix}"
        self._pending = PendingPairing(
            code=code,
            expires_at=ts + self._ttl,
            bot_username=bot_username.lstrip("@"),
        )
        return self._pending

    def current(self, *, now: float | None = None) -> PendingPairing | None:
        if self._pending is None:
            return None
        ts = time.time() if now is None else now
        if ts > self._pending.expires_at:
            self._pending = None
            return None
        return self._pending

    def verify_and_consume(self, candidate_code: str, *, now: float | None = None) -> bool:
        pending = self.current(now=now)
        if pending is None:
            return False
        if candidate_code.strip().upper() == pending.code.upper():
            self._pending = None
            return True
        return False
