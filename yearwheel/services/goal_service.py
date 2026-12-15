"""Quarterly Themes and WOOP (Mental Contrasting + Implementation Intentions) service.

Behavioral Basis (see RESEARCH.md §1):
Pure positive visioning ("indulging") lowers physiological energization and reduces
actual effort (Oettingen & Mayer, 2002). Pairing each Quarterly Theme with its
primary internal ``obstacle`` and a concrete ``if_then_plan`` (WOOP / MCII)
reverses that effect (Wang et al., 2021, g = 0.34 across 21 studies; Gollwitzer &
Sheeran, 2006 implementation intentions d ≈ 0.65).
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date

from yearwheel.config import local_today, quarter_label_for
from yearwheel.storage.repositories import areas as areas_repo
from yearwheel.storage.repositories import goals as goals_repo
from yearwheel.storage.repositories import settings as settings_repo


@dataclass(frozen=True)
class GoalView:
    id: int
    quarter_label: str
    due_date: str | None
    title: str
    obstacle: str
    if_then_plan: str
    area_ids: list[str]
    area_names: list[str]
    completed_count: int
    total_count: int
    milestones: list[goals_repo.MilestoneRecord]


def list_quarter_goals(
    conn: sqlite3.Connection,
    *,
    quarter_label: str | None = None,
    today: date | None = None,
) -> list[GoalView]:
    profile = settings_repo.get_profile(conn)
    ref_today = today or local_today(profile.timezone)
    q_label = quarter_label or quarter_label_for(ref_today)

    area_name_map = {a.id: a.name for a in areas_repo.list_life_areas(conn, include_archived=True)}
    records = goals_repo.list_goals(conn, quarter_label=q_label)

    views: list[GoalView] = []
    for g in records:
        done = sum(1 for m in g.milestones if m.is_completed)
        views.append(
            GoalView(
                id=g.id,
                quarter_label=g.quarter_label,
                due_date=g.due_date,
                title=g.title,
                obstacle=g.obstacle,
                if_then_plan=g.if_then_plan,
                area_ids=g.area_ids,
                area_names=[area_name_map.get(aid, aid) for aid in g.area_ids],
                completed_count=done,
                total_count=len(g.milestones),
                milestones=g.milestones,
            )
        )
    return views


def create_woop_goal(
    conn: sqlite3.Connection,
    *,
    title: str,
    quarter_label: str | None = None,
    due_date: str | None = None,
    obstacle: str = "",
    if_then_plan: str = "",
    area_ids: list[str] | None = None,
    milestones: list[str] | None = None,
    today: date | None = None,
) -> GoalView:
    if not title.strip():
        raise ValueError("Goal title cannot be empty.")
    profile = settings_repo.get_profile(conn)
    ref_today = today or local_today(profile.timezone)
    q_label = quarter_label or quarter_label_for(ref_today)

    created = goals_repo.create_goal(
        conn,
        quarter_label=q_label,
        title=title,
        due_date=due_date,
        obstacle=obstacle,
        if_then_plan=if_then_plan,
        area_ids=area_ids,
        milestones=milestones,
    )
    settings_repo.update_profile(conn, last_active_date=ref_today.isoformat())
    views = [
        g
        for g in list_quarter_goals(conn, quarter_label=q_label, today=ref_today)
        if g.id == created.id
    ]
    return views[0]


def toggle_milestone(
    conn: sqlite3.Connection, *, milestone_id: int, completed: bool, today: date | None = None
) -> goals_repo.MilestoneRecord:
    updated = goals_repo.toggle_milestone(conn, milestone_id, completed)
    if updated is None:
        raise ValueError(f"Milestone {milestone_id} not found.")
    profile = settings_repo.get_profile(conn)
    ref_today = today or local_today(profile.timezone)
    settings_repo.update_profile(conn, last_active_date=ref_today.isoformat())
    return updated
