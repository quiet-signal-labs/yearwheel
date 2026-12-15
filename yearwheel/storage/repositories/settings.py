"""Repository for single-user profile and application preferences."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass

from yearwheel.config import utc_now_iso


@dataclass(frozen=True)
class ProfileRecord:
    display_name: str
    timezone: str
    challenge_title: str
    challenge_start: str
    onboarding_status: str
    theme_mode: str
    brain_provider: str
    brain_model: str
    daily_call_cap: int
    quiet_hours_start: str
    quiet_hours_end: str
    telegram_chat_id: str | None
    coach_tone: str
    voice_mode: str
    voice_provider: str
    voice_id: str
    voice_triggers: list[str]
    monthly_grace_quota: int
    cadence_state: str
    missed_pings_count: int
    last_active_date: str | None


def _row_to_profile(row: sqlite3.Row) -> ProfileRecord:
    triggers_raw = row["voice_triggers_json"] or "[]"
    try:
        triggers = [str(x) for x in json.loads(triggers_raw)]
    except ValueError:
        triggers = []
    return ProfileRecord(
        display_name=str(row["display_name"]),
        timezone=str(row["timezone"]),
        challenge_title=str(row["challenge_title"]),
        challenge_start=str(row["challenge_start"]),
        onboarding_status=str(row["onboarding_status"]),
        theme_mode=str(row["theme_mode"]),
        brain_provider=str(row["brain_provider"]),
        brain_model=str(row["brain_model"]),
        daily_call_cap=int(row["daily_call_cap"]),
        quiet_hours_start=str(row["quiet_hours_start"]),
        quiet_hours_end=str(row["quiet_hours_end"]),
        telegram_chat_id=str(row["telegram_chat_id"]) if row["telegram_chat_id"] else None,
        coach_tone=str(row["coach_tone"]),
        voice_mode=str(row["voice_mode"]),
        voice_provider=str(row["voice_provider"]),
        voice_id=str(row["voice_id"]),
        voice_triggers=triggers,
        monthly_grace_quota=int(row["monthly_grace_quota"]),
        cadence_state=str(row["cadence_state"]),
        missed_pings_count=int(row["missed_pings_count"]),
        last_active_date=str(row["last_active_date"]) if row["last_active_date"] else None,
    )


def get_profile(conn: sqlite3.Connection) -> ProfileRecord:
    row = conn.execute("SELECT * FROM profile WHERE id = 1").fetchone()
    if row is None:
        raise RuntimeError("Profile row missing; run migrations first.")
    return _row_to_profile(row)


_UPDATABLE_COLUMNS: frozenset[str] = frozenset(
    {
        "display_name",
        "timezone",
        "challenge_title",
        "challenge_start",
        "onboarding_status",
        "theme_mode",
        "brain_provider",
        "brain_model",
        "daily_call_cap",
        "quiet_hours_start",
        "quiet_hours_end",
        "telegram_chat_id",
        "coach_tone",
        "voice_mode",
        "voice_provider",
        "voice_id",
        "voice_triggers_json",
        "monthly_grace_quota",
        "cadence_state",
        "missed_pings_count",
        "last_active_date",
    }
)


def update_profile(conn: sqlite3.Connection, **fields: object) -> ProfileRecord:
    invalid = set(fields) - _UPDATABLE_COLUMNS
    if invalid:
        raise ValueError(f"Unsupported profile fields: {sorted(invalid)}")
    if not fields:
        return get_profile(conn)
    fields["updated_at"] = utc_now_iso()
    assignments = ", ".join(f"{col} = ?" for col in fields)
    values = list(fields.values())
    conn.execute(f"UPDATE profile SET {assignments} WHERE id = 1", values)
    return get_profile(conn)
