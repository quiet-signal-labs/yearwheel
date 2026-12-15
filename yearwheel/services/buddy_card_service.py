"""Privacy-safe local Weekly Buddy Card generator.

Behavioral Basis (see RESEARCH.md §4):
Harkin et al. (2016, Psychological Bulletin, 138 studies, N=19,951) found that
externally reporting goal progress more than doubles goal attainment compared to
silent private tracking (d ≈ 0.47-0.55 vs 0.19). Dr. Gail Matthews' study (N=267)
found written goals + weekly progress reports to a friend hit a 76% success rate
versus 43% for private goals (+33 percentage points).

Privacy Invariant:
This card intentionally includes ONLY high-level momentum (composite score, delta,
7-day consistency %, and Spotlight area scores) and strictly excludes private
1-Year Vision prose, personal reflections, and individual daily task titles.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta

from yearwheel.config import local_today
from yearwheel.services.wheel_service import get_wheel_overview
from yearwheel.storage.repositories import planner as planner_repo
from yearwheel.storage.repositories import settings as settings_repo


@dataclass(frozen=True)
class BuddySpotlightRow:
    name: str
    score: float
    delta: float


@dataclass(frozen=True)
class WeeklyBuddyCard:
    week_label: str
    month_index: int
    total_score: float
    max_possible_score: float
    delta_total: float
    weekly_consistency_pct: int
    spotlights: list[BuddySpotlightRow]
    share_text: str


def build_weekly_buddy_card(
    conn: sqlite3.Connection, *, today: date | None = None
) -> WeeklyBuddyCard:
    """Compute a privacy-safe shareable weekly check-in summary."""
    profile = settings_repo.get_profile(conn)
    ref_today = today or local_today(profile.timezone)
    overview = get_wheel_overview(conn, today=ref_today)

    # 7-day habit consistency (routines only — never exposes personal task titles)
    week_start = ref_today - timedelta(days=6)
    tasks_7d = planner_repo.list_tasks_in_range(conn, week_start.isoformat(), ref_today.isoformat())
    routine_tasks = [t for t in tasks_7d if t.routine_id is not None]
    done_count = sum(1 for t in routine_tasks if t.is_completed)
    consistency_pct = round((done_count / len(routine_tasks)) * 100) if routine_tasks else 0

    spotlights = [
        BuddySpotlightRow(name=a.name, score=a.current_score, delta=a.delta)
        for a in overview.areas
        if a.is_spotlight
    ]
    if not spotlights:
        spotlights = [
            BuddySpotlightRow(name=a.name, score=a.current_score, delta=a.delta)
            for a in overview.areas[:3]
        ]

    iso_week = ref_today.isocalendar().week
    week_label = f"Week {iso_week} · {ref_today.strftime('%b %-d')}"
    delta_str = f"{'+' if overview.delta_total >= 0 else ''}{overview.delta_total:g}"

    lines = [
        f"Yearwheel Check-In ({week_label} · Month {overview.current_month_index}/12)",
        f"Wheel Score: {overview.total_score:g} / {overview.max_possible_score:g} ({delta_str} since Month 1)",
        f"7-Day Routine Consistency: {consistency_pct}%",
        "",
        f"{overview.quarter_label} Focus Areas:",
    ]
    for s in spotlights:
        sd = f"{'+' if s.delta >= 0 else ''}{s.delta:g}"
        lines.append(f"• {s.name}: {s.score:g}/10 ({sd})")

    return WeeklyBuddyCard(
        week_label=week_label,
        month_index=overview.current_month_index,
        total_score=overview.total_score,
        max_possible_score=overview.max_possible_score,
        delta_total=overview.delta_total,
        weekly_consistency_pct=consistency_pct,
        spotlights=spotlights,
        share_text="\n".join(lines),
    )
