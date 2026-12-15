"""Deterministic Habit -> Wheel correlation insights and Today's Lever bridge.

Behavioral Basis (see RESEARCH.md §6):
ACM CHI Personal Informatics research demonstrates that passive charts rarely drive
behavior change on their own. Dashboards succeed when they answer three questions:
1) Personal momentum vs. baseline, 2) Cross-domain cause-and-effect (which daily
habits moved which life areas), and 3) One clear actionable next step right now.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date, timedelta

from yearwheel.config import local_today
from yearwheel.services.goal_service import list_quarter_goals
from yearwheel.services.wheel_service import get_wheel_overview
from yearwheel.storage.repositories import planner as planner_repo
from yearwheel.storage.repositories import settings as settings_repo


@dataclass(frozen=True)
class CorrelationChip:
    area_id: str
    area_name: str
    tone: str  # positive | accent | attention
    text: str


@dataclass(frozen=True)
class TodaysLever:
    area_id: str
    area_name: str
    area_score: float
    prompt: str
    action_title: str


@dataclass(frozen=True)
class DashboardInsights:
    todays_lever: TodaysLever | None
    correlations: list[CorrelationChip]


def compute_insights(conn: sqlite3.Connection, *, today: date | None = None) -> DashboardInsights:
    """Compute deterministic Habit -> Wheel correlation chips and Today's Lever."""
    profile = settings_repo.get_profile(conn)
    ref_today = today or local_today(profile.timezone)

    overview = get_wheel_overview(conn, today=ref_today)
    goals = list_quarter_goals(conn, quarter_label=overview.quarter_label, today=ref_today)

    # 1. Today's Lever: pick the lowest-scoring Spotlight area (or lowest active area).
    spotlight_areas = [a for a in overview.areas if a.is_spotlight]
    candidates = spotlight_areas if spotlight_areas else overview.areas
    lever: TodaysLever | None = None

    if candidates:
        lowest = min(candidates, key=lambda a: (a.current_score, a.sort_order))
        # Find an open task today for this area, or fall back to linked WOOP If-Then / routine.
        today_tasks = planner_repo.list_tasks_for_date(conn, ref_today.isoformat())
        open_area_task = next(
            (t for t in today_tasks if t.area_id == lowest.id and not t.is_completed),
            None,
        )
        linked_goal = next((g for g in goals if lowest.id in g.area_ids), None)
        if open_area_task:
            action_title = open_area_task.title
        elif linked_goal and linked_goal.if_then_plan:
            action_title = linked_goal.if_then_plan
        else:
            action_title = f"Schedule one 15-minute action for {lowest.name}"

        scope_word = (
            f"{overview.quarter_label} Spotlight gap"
            if lowest.is_spotlight
            else "biggest growth opportunity"
        )
        lever = TodaysLever(
            area_id=lowest.id,
            area_name=lowest.name,
            area_score=lowest.current_score,
            prompt=f"is your {scope_word} — next step:",
            action_title=action_title,
        )

    # 2. Habit -> Wheel Correlations (last 30 days of routine consistency vs. Wheel delta).
    window_start = (ref_today - timedelta(days=30)).isoformat()
    tasks_30d = planner_repo.list_tasks_in_range(conn, window_start, ref_today.isoformat())

    totals_by_area: dict[str, int] = {}
    done_by_area: dict[str, int] = {}
    for t in tasks_30d:
        if t.area_id and t.routine_id is not None:
            totals_by_area[t.area_id] = totals_by_area.get(t.area_id, 0) + 1
            if t.is_completed:
                done_by_area[t.area_id] = done_by_area.get(t.area_id, 0) + 1

    chips: list[CorrelationChip] = []
    # Sort areas by strongest positive movement first, then spotlight attention.
    ranked = sorted(overview.areas, key=lambda a: (-a.delta, not a.is_spotlight))
    for area in ranked:
        tot = totals_by_area.get(area.id, 0)
        done = done_by_area.get(area.id, 0)
        if tot < 3:
            continue
        pct = round((done / tot) * 100)
        if pct >= 70 and area.delta > 0:
            chips.append(
                CorrelationChip(
                    area_id=area.id,
                    area_name=area.name,
                    tone="positive",
                    text=(
                        f"↗ {area.name} routines hit {pct}% (30d) → "
                        f"score rose {area.baseline_score:g} → {area.current_score:g}"
                    ),
                )
            )
        elif area.is_spotlight and pct < 60:
            chips.append(
                CorrelationChip(
                    area_id=area.id,
                    area_name=area.name,
                    tone="attention",
                    text=(
                        f"→ {area.name} routines at {pct}% (30d) · "
                        f"active {overview.quarter_label} Spotlight"
                    ),
                )
            )
        if len(chips) >= 3:
            break

    # If fewer than 2 correlation chips yet, add top positive mover from Wheel delta alone.
    if not chips:
        top_mover = max(overview.areas, key=lambda a: a.delta, default=None)
        if top_mover and top_mover.delta > 0:
            chips.append(
                CorrelationChip(
                    area_id=top_mover.id,
                    area_name=top_mover.name,
                    tone="accent",
                    text=(
                        f"↗ Strongest lift since Month 1: {top_mover.name} "
                        f"(+{top_mover.delta:g} pts)"
                    ),
                )
            )

    return DashboardInsights(todays_lever=lever, correlations=chips)
