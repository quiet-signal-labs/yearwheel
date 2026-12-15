"""Daily Planner, Flexible Streak Engine, Monthly Grace Passes & Fresh Start service.

Behavioral Basis (see RESEARCH.md):
- Broken-Streak Protection & Emergency Reserves (§3): A single broken rigid streak
  drops engagement lower than never tracking at all (Silverman & Barasch, 2023, JCR).
  Pairing goals with small "Emergency Reserves" (Monthly Grace Passes) lifts goal-
  adherence days by ~40% (Sharif & Shu, 2017, JMR). Duolingo empirical data shows
  reaching a 7-day streak makes next-day return 2.4x more likely.
- Lived Informatics & Fresh Start Re-Entry (§5): Lapsing is normal; returning after
  4+ quiet days surfaces a calm zero-guilt Fresh Start banner instead of a wall of
  red overdue tasks (Epstein et al., UbiComp/CHI; Dai, Milkman & Riis, 2014).
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta

from yearwheel.config import FRESH_START_LAPSE_DAYS, local_today, quarter_label_for
from yearwheel.storage.repositories import areas as areas_repo
from yearwheel.storage.repositories import planner as planner_repo
from yearwheel.storage.repositories import settings as settings_repo
from yearwheel.storage.repositories import wheel as wheel_repo

SECTIONS = ("today", "morning", "midday", "evening")
SECTION_LABELS = {
    "today": "Just for this day",
    "morning": "Morning",
    "midday": "Mid-Day",
    "evening": "Evening",
}
DOW_SHORT = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")


@dataclass(frozen=True)
class TaskView:
    id: int
    task_date: str
    section: str
    title: str
    routine_id: int | None
    area_id: str | None
    area_name: str | None
    is_spotlight: bool
    is_completed: bool
    streak_days: int
    weekly_completed: int | None
    weekly_target: int | None
    badge_label: str


@dataclass(frozen=True)
class WeekDaySummary:
    date: str
    dow: str
    day_num: int
    completed: int
    total: int
    pct: int
    is_selected: bool
    is_today: bool
    has_grace_pass: bool
    preview_label: str


@dataclass(frozen=True)
class ComingUpItem:
    id: int
    task_date: str
    section: str
    title: str
    days_until: int
    area_name: str | None


@dataclass(frozen=True)
class GraceReserveStatus:
    month_key: str
    quota: int
    used: int
    remaining: int
    protected_today: bool
    applied_dates: list[str]


@dataclass(frozen=True)
class FreshStartBanner:
    show: bool
    days_away: int
    message: str


@dataclass(frozen=True)
class PlannerDayView:
    selected_date: str
    today_date: str
    weekday_label: str
    completed_count: int
    total_count: int
    completion_pct: int
    has_seven_day_anchor: bool
    top_anchor_streaks: list[str]
    week_strip: list[WeekDaySummary]
    sections: dict[str, list[TaskView]]
    coming_up: list[ComingUpItem]
    grace_reserves: GraceReserveStatus
    fresh_start: FreshStartBanner


def _routine_applies_on(routine: planner_repo.RoutineRecord, d: date) -> bool:
    if not routine.is_active:
        return False
    if routine.cadence == "weekly_target":
        return True
    return d.weekday() in routine.days_of_week


def materialize_routines_for_date(conn: sqlite3.Connection, target_date: date) -> int:
    """Idempotently materialize active routines for ``target_date``."""
    date_str = target_date.isoformat()
    routines = planner_repo.list_routines(conn, active_only=True)
    existing = planner_repo.list_tasks_for_date(conn, date_str)
    existing_routine_ids = {t.routine_id for t in existing if t.routine_id is not None}

    inserted = 0
    for r in routines:
        if r.id in existing_routine_ids:
            continue
        if not _routine_applies_on(r, target_date):
            continue
        planner_repo.create_task(
            conn,
            task_date=date_str,
            section=r.section,
            title=r.title,
            routine_id=r.id,
            area_id=r.area_id,
            goal_id=r.goal_id,
            sort_order=r.sort_order,
        )
        inserted += 1
    return inserted


def compute_flexible_streak(
    routine: planner_repo.RoutineRecord,
    ref_date: date,
    completed_dates: set[date],
    protected_dates: set[date],
) -> int:
    """Compute a routine's consecutive streak, bridging cleanly over Grace Pass dates.

    Behavioral Basis (RESEARCH.md §3):
    Silverman & Barasch (2023, JCR) & Sharif & Shu (2017, JMR) show that allowing
    constrained Emergency Reserves (Grace Passes) prevents the post-break cliff
    where users abandon tracking after one missed day.
    """
    streak = 0
    cursor = ref_date

    # If today isn't completed yet (and not protected), start counting from yesterday
    # so an intact streak remains visible throughout the day.
    if cursor not in completed_dates and cursor not in protected_dates:
        cursor = cursor - timedelta(days=1)

    for _ in range(365):
        if not _routine_applies_on(routine, cursor):
            cursor -= timedelta(days=1)
            continue
        if cursor in completed_dates:
            streak += 1
            cursor -= timedelta(days=1)
        elif cursor in protected_dates:
            # Grace Pass preserves streak continuity without inflating completed count.
            cursor -= timedelta(days=1)
        else:
            break
    return streak


def _week_bounds_sunday(d: date) -> tuple[date, date]:
    """Return (Sunday, Saturday) inclusive bounds containing ``d``."""
    days_since_sunday = (d.weekday() + 1) % 7
    sunday = d - timedelta(days=days_since_sunday)
    return sunday, sunday + timedelta(days=6)


def get_planner_day(
    conn: sqlite3.Connection,
    *,
    selected_date: date | None = None,
    today: date | None = None,
) -> PlannerDayView:
    """Return the full deterministic Daily Planner view for ``selected_date``."""
    profile = settings_repo.get_profile(conn)
    ref_today = today or local_today(profile.timezone)
    target = selected_date or ref_today

    # Materialize routines for the selected day (and today if viewing today's week).
    if target >= ref_today - timedelta(days=1):
        materialize_routines_for_date(conn, target)

    week_start, week_end = _week_bounds_sunday(target)
    lookback_start = target - timedelta(days=90)
    history_tasks = planner_repo.list_tasks_in_range(
        conn, lookback_start.isoformat(), week_end.isoformat()
    )
    grace_passes = planner_repo.list_all_grace_passes_in_range(
        conn, lookback_start.isoformat(), week_end.isoformat()
    )

    routines = {r.id: r for r in planner_repo.list_routines(conn, active_only=False)}
    area_map = {a.id: a.name for a in areas_repo.list_life_areas(conn, include_archived=True)}
    spotlights = set(wheel_repo.list_spotlights(conn, quarter_label_for(target)))

    # Index completed dates per routine + protected dates per routine (including whole-day passes).
    completed_by_routine: dict[int, set[date]] = {}
    for t in history_tasks:
        if t.routine_id is not None and t.is_completed:
            completed_by_routine.setdefault(t.routine_id, set()).add(
                date.fromisoformat(t.task_date)
            )

    whole_day_grace: set[date] = set()
    routine_grace: dict[int, set[date]] = {}
    for gp in grace_passes:
        gp_date = date.fromisoformat(gp.applied_date)
        if gp.routine_id is None:
            whole_day_grace.add(gp_date)
        else:
            routine_grace.setdefault(gp.routine_id, set()).add(gp_date)

    # Build tasks grouped by section for target date.
    day_tasks = planner_repo.list_tasks_for_date(conn, target.isoformat())
    sections: dict[str, list[TaskView]] = {s: [] for s in SECTIONS}
    anchor_streaks: list[str] = []

    for t in day_tasks:
        streak_days = 0
        weekly_done: int | None = None
        weekly_target: int | None = None
        badge = ""

        if t.routine_id is not None and t.routine_id in routines:
            routine = routines[t.routine_id]
            r_completed = completed_by_routine.get(routine.id, set())
            if routine.cadence == "weekly_target" and routine.weekly_target:
                weekly_target = routine.weekly_target
                weekly_done = sum(1 for d in r_completed if week_start <= d <= week_end)
                badge = f"{weekly_done} of {weekly_target} this wk"
            else:
                r_protected = whole_day_grace | routine_grace.get(routine.id, set())
                streak_days = compute_flexible_streak(routine, target, r_completed, r_protected)
                if streak_days > 0:
                    badge = f"{streak_days}d streak"
                if streak_days >= 7:
                    anchor_streaks.append(f"{routine.title} ({streak_days}d)")
        elif t.area_id and t.area_id in spotlights:
            badge = f"Spotlight · {area_map.get(t.area_id, '')}".strip(" ·")

        sec_key = t.section if t.section in sections else "today"
        sections[sec_key].append(
            TaskView(
                id=t.id,
                task_date=t.task_date,
                section=sec_key,
                title=t.title,
                routine_id=t.routine_id,
                area_id=t.area_id,
                area_name=area_map.get(t.area_id) if t.area_id else None,
                is_spotlight=bool(t.area_id and t.area_id in spotlights),
                is_completed=t.is_completed,
                streak_days=streak_days,
                weekly_completed=weekly_done,
                weekly_target=weekly_target,
                badge_label=badge,
            )
        )

    # Build 7-day week strip summaries.
    tasks_by_date: dict[str, list[planner_repo.DailyTaskRecord]] = {}
    for t in history_tasks:
        tasks_by_date.setdefault(t.task_date, []).append(t)

    week_strip: list[WeekDaySummary] = []
    for offset in range(7):
        d = week_start + timedelta(days=offset)
        d_str = d.isoformat()
        d_tasks = tasks_by_date.get(d_str, [])
        d_done = sum(1 for x in d_tasks if x.is_completed)
        d_tot = len(d_tasks)
        d_pct = round((d_done / d_tot) * 100) if d_tot else 0
        one_off = next((x.title for x in d_tasks if x.routine_id is None), "")
        week_strip.append(
            WeekDaySummary(
                date=d_str,
                dow=DOW_SHORT[d.weekday()],
                day_num=d.day,
                completed=d_done,
                total=d_tot,
                pct=d_pct,
                is_selected=d == target,
                is_today=d == ref_today,
                has_grace_pass=d in whole_day_grace,
                preview_label="Today" if d == ref_today else one_off,
            )
        )

    # Coming Up items after target date.
    upcoming_raw = planner_repo.list_coming_up(conn, target.isoformat(), limit=10)
    coming_up = [
        ComingUpItem(
            id=u.id,
            task_date=u.task_date,
            section=u.section,
            title=u.title,
            days_until=(date.fromisoformat(u.task_date) - target).days,
            area_name=area_map.get(u.area_id) if u.area_id else None,
        )
        for u in upcoming_raw
    ]

    # Monthly Grace Reserves status.
    month_key = target.isoformat()[:7]
    month_passes = planner_repo.list_grace_passes_for_month(conn, month_key)
    used_count = len(month_passes)
    remaining = max(0, profile.monthly_grace_quota - used_count)
    grace_status = GraceReserveStatus(
        month_key=month_key,
        quota=profile.monthly_grace_quota,
        used=used_count,
        remaining=remaining,
        protected_today=any(gp.applied_date == target.isoformat() for gp in month_passes),
        applied_dates=[gp.applied_date for gp in month_passes],
    )

    # Zero-Guilt Fresh Start Re-Entry check (Epstein et al.; Dai, Milkman & Riis, 2014).
    days_away = 0
    if profile.last_active_date:
        days_away = (ref_today - date.fromisoformat(profile.last_active_date)).days
    show_fresh = days_away >= FRESH_START_LAPSE_DAYS and target == ref_today
    fresh_start = FreshStartBanner(
        show=show_fresh,
        days_away=max(0, days_away),
        message=(
            f"Welcome back after {days_away} quiet days — clean slate today. "
            "No overdue backlog; pick just one tiny promise to restart momentum."
            if show_fresh
            else ""
        ),
    )

    done_today = sum(1 for t in day_tasks if t.is_completed)
    total_today = len(day_tasks)
    pct_today = round((done_today / total_today) * 100) if total_today else 0

    return PlannerDayView(
        selected_date=target.isoformat(),
        today_date=ref_today.isoformat(),
        weekday_label=target.strftime("%A, %B %-d"),
        completed_count=done_today,
        total_count=total_today,
        completion_pct=pct_today,
        has_seven_day_anchor=len(anchor_streaks) > 0,
        top_anchor_streaks=anchor_streaks[:3],
        week_strip=week_strip,
        sections=sections,
        coming_up=coming_up,
        grace_reserves=grace_status,
        fresh_start=fresh_start,
    )


def apply_grace_pass(
    conn: sqlite3.Connection,
    *,
    applied_date: date | None = None,
    routine_id: int | None = None,
    note: str = "",
    today: date | None = None,
) -> GraceReserveStatus:
    """Spend 1 Monthly Grace Pass to protect streaks on ``applied_date``.

    Behavioral Basis (RESEARCH.md §3):
    Enforcing a small finite monthly quota preserves the "slack with a cost"
    psychological mechanism (Sharif & Shu, 2017, JMR): people work harder to avoid
    spending a pass, yet don't quit when life inevitably intervenes.
    """
    profile = settings_repo.get_profile(conn)
    ref_today = today or local_today(profile.timezone)
    target = applied_date or ref_today
    target_str = target.isoformat()
    month_key = target_str[:7]

    existing = planner_repo.list_grace_passes_for_month(conn, month_key)
    if any(gp.applied_date == target_str and gp.routine_id == routine_id for gp in existing):
        raise ValueError("A Grace Pass is already applied for this date.")
    if len(existing) >= profile.monthly_grace_quota:
        raise ValueError(
            f"All {profile.monthly_grace_quota} monthly Grace Passes have been used for {month_key}."
        )

    planner_repo.create_grace_pass(conn, applied_date=target_str, routine_id=routine_id, note=note)
    settings_repo.update_profile(conn, last_active_date=ref_today.isoformat())

    updated = planner_repo.list_grace_passes_for_month(conn, month_key)
    return GraceReserveStatus(
        month_key=month_key,
        quota=profile.monthly_grace_quota,
        used=len(updated),
        remaining=max(0, profile.monthly_grace_quota - len(updated)),
        protected_today=any(gp.applied_date == target_str for gp in updated),
        applied_dates=[gp.applied_date for gp in updated],
    )


def acknowledge_fresh_start(conn: sqlite3.Connection, *, today: date | None = None) -> None:
    """Mark today as active, clearing the Fresh Start re-entry banner."""
    profile = settings_repo.get_profile(conn)
    ref_today = today or local_today(profile.timezone)
    settings_repo.update_profile(
        conn,
        last_active_date=ref_today.isoformat(),
        cadence_state="normal",
        missed_pings_count=0,
    )
