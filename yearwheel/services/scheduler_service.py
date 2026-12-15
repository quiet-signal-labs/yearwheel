"""Laptop-friendly catch-up and adaptive anti-fatigue check-in scheduler.

Behavioral Basis (see RESEARCH.md):
- Adaptive Anti-Fatigue Cadence (§5): Fixed high-frequency messaging triggers
  notification fatigue and Week-2 churn; controlling reminders trigger reactance
  (Deci & Ryan SDT). After 3 unanswered daily check-ins, Yearwheel automatically
  downshifts to pause daily pings with a warm, zero-guilt note.
- Fresh Start Re-Entry (§5): Temporal landmarks separate the "old self" from a
  clean slate—driving +33.4% gym visits / +62.9% goal commitments on Mondays and
  +14.4% / +23.6% on the 1st of the month (Dai, Milkman & Riis, 2014, Management
  Science; Epstein et al., Lived Informatics).
"""

from __future__ import annotations

import asyncio
import logging
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta

from yearwheel.brain.router import is_within_quiet_hours
from yearwheel.config import resolve_tz
from yearwheel.services import insights_service, planner_service
from yearwheel.storage.db import Database
from yearwheel.storage.repositories import settings as settings_repo
from yearwheel.telegram.bot import TelegramBotBridge
from yearwheel.telegram.formatter import evening_checkin_keyboard

logger = logging.getLogger("yearwheel.scheduler")

MAX_MISSED_DAILY_PINGS = 3

CATCHUP_WINDOW_HOURS: dict[str, int] = {
    "daily_morning": 6,
    "daily_evening": 6,
    "weekly": 48,
    "monthly": 168,
}


@dataclass(frozen=True)
class ScheduleRecord:
    id: int
    kind: str
    enabled: bool
    channel: str
    time_local: str
    day_of_week: int | None
    day_of_month: int | None
    last_sent_at: str | None


def list_schedules(conn: sqlite3.Connection) -> list[ScheduleRecord]:
    rows = conn.execute("SELECT * FROM checkin_schedules ORDER BY id ASC").fetchall()
    return [
        ScheduleRecord(
            id=int(r["id"]),
            kind=str(r["kind"]),
            enabled=bool(r["enabled"]),
            channel=str(r["channel"]),
            time_local=str(r["time_local"]),
            day_of_week=int(r["day_of_week"]) if r["day_of_week"] is not None else None,
            day_of_month=int(r["day_of_month"]) if r["day_of_month"] is not None else None,
            last_sent_at=str(r["last_sent_at"]) if r["last_sent_at"] else None,
        )
        for r in rows
    ]


def update_schedule(
    conn: sqlite3.Connection,
    kind: str,
    *,
    enabled: bool | None = None,
    time_local: str | None = None,
    day_of_week: int | None = None,
    day_of_month: int | None = None,
) -> ScheduleRecord | None:
    fields: dict[str, object] = {}
    if enabled is not None:
        fields["enabled"] = 1 if enabled else 0
    if time_local is not None:
        fields["time_local"] = time_local.strip()
    if day_of_week is not None:
        fields["day_of_week"] = day_of_week
    if day_of_month is not None:
        fields["day_of_month"] = day_of_month
    if fields:
        assignments = ", ".join(f"{k} = ?" for k in fields)
        conn.execute(
            f"UPDATE checkin_schedules SET {assignments} WHERE kind = ?",
            [*fields.values(), kind],
        )
    matches = [s for s in list_schedules(conn) if s.kind == kind]
    return matches[0] if matches else None


def _most_recent_slot(schedule: ScheduleRecord, now_local: datetime) -> datetime | None:
    """Compute the most recent scheduled local datetime <= ``now_local``."""
    try:
        hh, mm = (int(p) for p in schedule.time_local.split(":"))
    except ValueError:
        return None

    candidate = now_local.replace(hour=hh, minute=mm, second=0, microsecond=0)

    if schedule.kind in ("daily_morning", "daily_evening"):
        if candidate > now_local:
            candidate -= timedelta(days=1)
        return candidate

    if schedule.kind == "weekly":
        target_dow = schedule.day_of_week if schedule.day_of_week is not None else 6
        days_back = (now_local.weekday() - target_dow) % 7
        candidate = candidate - timedelta(days=days_back)
        if candidate > now_local:
            candidate -= timedelta(days=7)
        return candidate

    if schedule.kind == "monthly":
        dom = max(1, min(28, schedule.day_of_month or 1))
        candidate = candidate.replace(day=dom)
        if candidate > now_local:
            prev_month_end = candidate.replace(day=1) - timedelta(days=1)
            candidate = prev_month_end.replace(day=dom, hour=hh, minute=mm, second=0, microsecond=0)
        return candidate

    return None


def is_schedule_due(schedule: ScheduleRecord, now_local: datetime) -> bool:
    """Return True if ``schedule`` has an unsent slot within its catch-up window."""
    if not schedule.enabled:
        return False
    slot = _most_recent_slot(schedule, now_local)
    if slot is None:
        return False

    window = timedelta(hours=CATCHUP_WINDOW_HOURS.get(schedule.kind, 6))
    if now_local - slot > window:
        return False

    if schedule.last_sent_at:
        try:
            last_sent = datetime.fromisoformat(schedule.last_sent_at.replace("Z", "+00:00"))
            if last_sent.astimezone(now_local.tzinfo) >= slot:
                return False
        except ValueError:
            pass
    return True


def is_fresh_start_landmark(now_local: datetime) -> bool:
    """True on Monday or the 1st of the month (Dai, Milkman & Riis, 2014)."""
    return now_local.weekday() == 0 or now_local.day == 1


def _build_checkin_copy(
    conn: sqlite3.Connection, kind: str, now_local: datetime
) -> tuple[str, dict[str, object] | None]:
    today_date = now_local.date()
    day = planner_service.get_planner_day(conn, selected_date=today_date, today=today_date)
    insights = insights_service.compute_insights(conn, today=today_date)

    if kind == "daily_morning":
        lever = insights.todays_lever
        lever_line = (
            f"Today's biggest lever for {lever.area_name}: {lever.action_title}."
            if lever
            else "Pick one small promise to protect today."
        )
        streak_line = (
            f" Your {day.top_anchor_streaks[0]} streak is humming."
            if day.top_anchor_streaks
            else ""
        )
        return (
            f"Good morning!{streak_line} {lever_line} Reply anytime when you knock something out.",
            None,
        )

    if kind == "daily_evening":
        remaining = [t.title for sec in day.sections.values() for t in sec if not t.is_completed]
        if not remaining:
            return (
                "Clean sweep today—every promise checked off. Rest up and enjoy the momentum.",
                None,
            )
        sample = ", ".join(remaining[:2])
        msg = (
            f"Evening pulse: you've checked off {day.completed_count} of {day.total_count} today. "
            f"Still open: {sample}. Reply with what you finished—or tap below to protect today with a Grace Pass."
        )
        kb = evening_checkin_keyboard(day.grace_reserves.remaining)
        return msg, (kb or None)

    if kind == "weekly":
        return (
            "Sunday review time: open Yearwheel or reply here with one win from this week and one "
            "small adjustment for Monday's fresh start.",
            None,
        )

    return (
        "New month, fresh tick on your 12-Month Trajectory! Reply here or open Yearwheel for a "
        "calm 3-minute 30-day Wheel of Life re-score.",
        None,
    )


class CheckinScheduler:
    """Runs periodic due-checks with graceful sleep/wake catch-up and anti-fatigue logic."""

    def __init__(self, db: Database, telegram: TelegramBotBridge) -> None:
        self._db = db
        self._telegram = telegram
        self._stop_event = asyncio.Event()

    async def tick(self, *, now_utc: datetime | None = None) -> list[str]:
        """Evaluate all schedules once and deliver any due Telegram check-ins."""
        sent_kinds: list[str] = []

        with self._db.session() as conn:
            profile = settings_repo.get_profile(conn)
            tz = resolve_tz(profile.timezone)
            now_local = now_utc.astimezone(tz) if now_utc else datetime.now(tz)

            if not profile.telegram_chat_id:
                return []
            if is_within_quiet_hours(
                profile.quiet_hours_start,
                profile.quiet_hours_end,
                tz_name=profile.timezone,
                now=now_local,
            ):
                return []

            chat_id = profile.telegram_chat_id
            schedules = list_schedules(conn)

            for sched in schedules:
                if not is_schedule_due(sched, now_local):
                    continue

                is_daily = sched.kind in ("daily_morning", "daily_evening")

                # Adaptive Anti-Fatigue Cadence (Deci & Ryan SDT; Dai, Milkman & Riis, 2014):
                # While downshifted, hold all regular pings so the user is never double-messaged,
                # sending only one calm Fresh Start re-entry on Monday morning or the 1st.
                if profile.cadence_state == "downshifted":
                    if sched.kind == "daily_morning" and is_fresh_start_landmark(now_local):
                        fresh_msg = (
                            "New week, clean slate. No backlog and no pressure—reply with one tiny "
                            "promise you'd like to keep today, or ignore this if life is still full."
                        )
                        delivered = await self._telegram.send_checkin(
                            chat_id, fresh_msg, trigger_kind="daily_morning"
                        )
                        if delivered != "failed":
                            conn.execute(
                                "UPDATE checkin_schedules SET last_sent_at = ? WHERE kind = ?",
                                (now_local.isoformat(), sched.kind),
                            )
                            sent_kinds.append("fresh_start")
                    continue

                if is_daily and profile.missed_pings_count >= MAX_MISSED_DAILY_PINGS:
                    pause_msg = (
                        "Looks like a packed stretch—I'm pausing daily check-ins so I'm not noise. "
                        "Reply anytime you're ready, or I'll check in gently on Monday morning."
                    )
                    await self._telegram.send_text(chat_id, pause_msg)
                    settings_repo.update_profile(conn, cadence_state="downshifted")
                    conn.execute(
                        "UPDATE checkin_schedules SET last_sent_at = ? WHERE kind = ?",
                        (now_local.isoformat(), sched.kind),
                    )
                    sent_kinds.append("downshifted")
                    profile = settings_repo.get_profile(conn)
                    continue

                text, markup = _build_checkin_copy(conn, sched.kind, now_local)
                delivered = await self._telegram.send_checkin(
                    chat_id, text, trigger_kind=sched.kind, reply_markup=markup
                )
                if delivered != "failed":
                    conn.execute(
                        "UPDATE checkin_schedules SET last_sent_at = ? WHERE kind = ?",
                        (now_local.isoformat(), sched.kind),
                    )
                    if is_daily:
                        settings_repo.update_profile(
                            conn, missed_pings_count=profile.missed_pings_count + 1
                        )
                        profile = settings_repo.get_profile(conn)
                    sent_kinds.append(sched.kind)

        return sent_kinds

    async def run_forever(self, *, interval_seconds: float = 60.0) -> None:
        while not self._stop_event.is_set():
            try:
                await self.tick()
            except asyncio.CancelledError:
                break
            except Exception as exc:
                logger.warning("Scheduler tick error (%s)", type(exc).__name__)
            try:
                await asyncio.wait_for(self._stop_event.wait(), timeout=interval_seconds)
            except TimeoutError:
                continue

    def stop(self) -> None:
        self._stop_event.set()
