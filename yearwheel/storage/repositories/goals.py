"""Repository for Quarterly Themes (with WOOP fields) and Milestones."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from yearwheel.config import utc_now_iso


@dataclass(frozen=True)
class MilestoneRecord:
    id: int
    goal_id: int
    title: str
    is_completed: bool
    completed_at: str | None
    sort_order: int


@dataclass(frozen=True)
class QuarterlyGoalRecord:
    id: int
    quarter_label: str
    due_date: str | None
    title: str
    obstacle: str
    if_then_plan: str
    sort_order: int
    status: str
    area_ids: list[str]
    milestones: list[MilestoneRecord]


def list_goals(
    conn: sqlite3.Connection, *, quarter_label: str | None = None
) -> list[QuarterlyGoalRecord]:
    if quarter_label:
        rows = conn.execute(
            """
            SELECT * FROM quarterly_goals
            WHERE quarter_label = ? AND status != 'archived'
            ORDER BY sort_order ASC, id ASC
            """,
            (quarter_label,),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT * FROM quarterly_goals
            WHERE status != 'archived'
            ORDER BY sort_order ASC, id ASC
            """
        ).fetchall()

    goal_ids = [int(r["id"]) for r in rows]
    areas_by_goal: dict[int, list[str]] = {gid: [] for gid in goal_ids}
    milestones_by_goal: dict[int, list[MilestoneRecord]] = {gid: [] for gid in goal_ids}

    if goal_ids:
        placeholders = ",".join("?" for _ in goal_ids)
        area_rows = conn.execute(
            f"""
            SELECT qga.goal_id, qga.area_id
            FROM quarterly_goal_areas qga
            JOIN life_areas la ON la.id = qga.area_id
            WHERE qga.goal_id IN ({placeholders})
            ORDER BY la.sort_order ASC
            """,
            goal_ids,
        ).fetchall()
        for ar in area_rows:
            areas_by_goal[int(ar["goal_id"])].append(str(ar["area_id"]))

        ms_rows = conn.execute(
            f"""
            SELECT * FROM goal_milestones
            WHERE goal_id IN ({placeholders})
            ORDER BY sort_order ASC, id ASC
            """,
            goal_ids,
        ).fetchall()
        for mr in ms_rows:
            milestones_by_goal[int(mr["goal_id"])].append(
                MilestoneRecord(
                    id=int(mr["id"]),
                    goal_id=int(mr["goal_id"]),
                    title=str(mr["title"]),
                    is_completed=bool(mr["is_completed"]),
                    completed_at=str(mr["completed_at"]) if mr["completed_at"] else None,
                    sort_order=int(mr["sort_order"]),
                )
            )

    return [
        QuarterlyGoalRecord(
            id=int(r["id"]),
            quarter_label=str(r["quarter_label"]),
            due_date=str(r["due_date"]) if r["due_date"] else None,
            title=str(r["title"]),
            obstacle=str(r["obstacle"]),
            if_then_plan=str(r["if_then_plan"]),
            sort_order=int(r["sort_order"]),
            status=str(r["status"]),
            area_ids=areas_by_goal[int(r["id"])],
            milestones=milestones_by_goal[int(r["id"])],
        )
        for r in rows
    ]


def create_goal(
    conn: sqlite3.Connection,
    *,
    quarter_label: str,
    title: str,
    due_date: str | None = None,
    obstacle: str = "",
    if_then_plan: str = "",
    area_ids: list[str] | None = None,
    milestones: list[str] | None = None,
    sort_order: int = 0,
) -> QuarterlyGoalRecord:
    now = utc_now_iso()
    cursor = conn.execute(
        """
        INSERT INTO quarterly_goals
            (quarter_label, due_date, title, obstacle, if_then_plan, sort_order, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, 'active', ?)
        """,
        (
            quarter_label,
            due_date,
            title.strip(),
            obstacle.strip(),
            if_then_plan.strip(),
            sort_order,
            now,
        ),
    )
    goal_id = int(cursor.lastrowid or 0)

    for aid in area_ids or []:
        conn.execute(
            "INSERT OR IGNORE INTO quarterly_goal_areas (goal_id, area_id) VALUES (?, ?)",
            (goal_id, aid),
        )

    for idx, ms_title in enumerate(milestones or []):
        conn.execute(
            """
            INSERT INTO goal_milestones (goal_id, title, is_completed, sort_order)
            VALUES (?, ?, 0, ?)
            """,
            (goal_id, ms_title.strip(), idx),
        )

    created = [g for g in list_goals(conn, quarter_label=quarter_label) if g.id == goal_id]
    if not created:
        raise RuntimeError(f"Failed to load created goal {goal_id}")
    return created[0]


def update_goal_woop(
    conn: sqlite3.Connection,
    *,
    goal_id: int,
    title: str | None = None,
    obstacle: str | None = None,
    if_then_plan: str | None = None,
) -> QuarterlyGoalRecord | None:
    fields: dict[str, object] = {}
    if title is not None:
        fields["title"] = title.strip()
    if obstacle is not None:
        fields["obstacle"] = obstacle.strip()
    if if_then_plan is not None:
        fields["if_then_plan"] = if_then_plan.strip()
    if fields:
        assignments = ", ".join(f"{k} = ?" for k in fields)
        conn.execute(
            f"UPDATE quarterly_goals SET {assignments} WHERE id = ?",
            [*fields.values(), goal_id],
        )
    matches = [g for g in list_goals(conn) if g.id == goal_id]
    return matches[0] if matches else None


def toggle_milestone(
    conn: sqlite3.Connection, milestone_id: int, completed: bool
) -> MilestoneRecord | None:
    completed_at = utc_now_iso() if completed else None
    conn.execute(
        "UPDATE goal_milestones SET is_completed = ?, completed_at = ? WHERE id = ?",
        (1 if completed else 0, completed_at, milestone_id),
    )
    row = conn.execute("SELECT * FROM goal_milestones WHERE id = ?", (milestone_id,)).fetchone()
    if row is None:
        return None
    return MilestoneRecord(
        id=int(row["id"]),
        goal_id=int(row["goal_id"]),
        title=str(row["title"]),
        is_completed=bool(row["is_completed"]),
        completed_at=str(row["completed_at"]) if row["completed_at"] else None,
        sort_order=int(row["sort_order"]),
    )
