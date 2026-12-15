"""Repository for daily routines, daily tasks, coming-up items, and Grace Passes."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from yearwheel.config import utc_now_iso


@dataclass(frozen=True)
class RoutineRecord:
    id: int
    title: str
    section: str
    cadence: str
    weekly_target: int | None
    days_of_week: list[int]
    area_id: str | None
    goal_id: int | None
    sort_order: int
    is_active: bool


@dataclass(frozen=True)
class DailyTaskRecord:
    id: int
    task_date: str
    section: str
    title: str
    routine_id: int | None
    area_id: str | None
    goal_id: int | None
    is_completed: bool
    completed_at: str | None
    sort_order: int


@dataclass(frozen=True)
class GracePassRecord:
    id: int
    month_key: str
    applied_date: str
    routine_id: int | None
    note: str
    created_at: str


def _parse_days(raw: str) -> list[int]:
    return [int(x) for x in raw.split(",") if x.strip().isdigit()]


def list_routines(conn: sqlite3.Connection, *, active_only: bool = True) -> list[RoutineRecord]:
    query = "SELECT * FROM routines"
    if active_only:
        query += " WHERE is_active = 1"
    query += " ORDER BY sort_order ASC, id ASC"
    rows = conn.execute(query).fetchall()
    return [
        RoutineRecord(
            id=int(r["id"]),
            title=str(r["title"]),
            section=str(r["section"]),
            cadence=str(r["cadence"]),
            weekly_target=int(r["weekly_target"]) if r["weekly_target"] is not None else None,
            days_of_week=_parse_days(str(r["days_of_week"])),
            area_id=str(r["area_id"]) if r["area_id"] else None,
            goal_id=int(r["goal_id"]) if r["goal_id"] is not None else None,
            sort_order=int(r["sort_order"]),
            is_active=bool(r["is_active"]),
        )
        for r in rows
    ]


def create_routine(
    conn: sqlite3.Connection,
    *,
    title: str,
    section: str,
    cadence: str = "daily",
    weekly_target: int | None = None,
    days_of_week: list[int] | None = None,
    area_id: str | None = None,
    goal_id: int | None = None,
    sort_order: int = 0,
) -> RoutineRecord:
    now = utc_now_iso()
    days_csv = ",".join(
        str(d) for d in (days_of_week if days_of_week is not None else [0, 1, 2, 3, 4, 5, 6])
    )
    cursor = conn.execute(
        """
        INSERT INTO routines
            (title, section, cadence, weekly_target, days_of_week, area_id, goal_id, sort_order, is_active, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?)
        """,
        (
            title.strip(),
            section,
            cadence,
            weekly_target,
            days_csv,
            area_id,
            goal_id,
            sort_order,
            now,
        ),
    )
    rid = int(cursor.lastrowid or 0)
    return RoutineRecord(
        id=rid,
        title=title.strip(),
        section=section,
        cadence=cadence,
        weekly_target=weekly_target,
        days_of_week=_parse_days(days_csv),
        area_id=area_id,
        goal_id=goal_id,
        sort_order=sort_order,
        is_active=True,
    )


def _row_to_task(r: sqlite3.Row) -> DailyTaskRecord:
    return DailyTaskRecord(
        id=int(r["id"]),
        task_date=str(r["task_date"]),
        section=str(r["section"]),
        title=str(r["title"]),
        routine_id=int(r["routine_id"]) if r["routine_id"] is not None else None,
        area_id=str(r["area_id"]) if r["area_id"] else None,
        goal_id=int(r["goal_id"]) if r["goal_id"] is not None else None,
        is_completed=bool(r["is_completed"]),
        completed_at=str(r["completed_at"]) if r["completed_at"] else None,
        sort_order=int(r["sort_order"]),
    )


def list_tasks_for_date(conn: sqlite3.Connection, task_date: str) -> list[DailyTaskRecord]:
    rows = conn.execute(
        """
        SELECT * FROM daily_tasks
        WHERE task_date = ?
        ORDER BY sort_order ASC, id ASC
        """,
        (task_date,),
    ).fetchall()
    return [_row_to_task(r) for r in rows]


def list_tasks_in_range(
    conn: sqlite3.Connection, start_date: str, end_date: str
) -> list[DailyTaskRecord]:
    rows = conn.execute(
        """
        SELECT * FROM daily_tasks
        WHERE task_date >= ? AND task_date <= ?
        ORDER BY task_date ASC, sort_order ASC, id ASC
        """,
        (start_date, end_date),
    ).fetchall()
    return [_row_to_task(r) for r in rows]


def list_coming_up(
    conn: sqlite3.Connection, after_date: str, limit: int = 12
) -> list[DailyTaskRecord]:
    rows = conn.execute(
        """
        SELECT * FROM daily_tasks
        WHERE task_date > ? AND routine_id IS NULL AND is_completed = 0
        ORDER BY task_date ASC, id ASC
        LIMIT ?
        """,
        (after_date, limit),
    ).fetchall()
    return [_row_to_task(r) for r in rows]


def create_task(
    conn: sqlite3.Connection,
    *,
    task_date: str,
    section: str,
    title: str,
    routine_id: int | None = None,
    area_id: str | None = None,
    goal_id: int | None = None,
    is_completed: bool = False,
    sort_order: int = 0,
) -> DailyTaskRecord:
    now = utc_now_iso()
    completed_at = now if is_completed else None
    cursor = conn.execute(
        """
        INSERT INTO daily_tasks
            (task_date, section, title, routine_id, area_id, goal_id, is_completed, completed_at, sort_order, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            task_date,
            section,
            title.strip(),
            routine_id,
            area_id,
            goal_id,
            1 if is_completed else 0,
            completed_at,
            sort_order,
            now,
        ),
    )
    tid = int(cursor.lastrowid or 0)
    row = conn.execute("SELECT * FROM daily_tasks WHERE id = ?", (tid,)).fetchone()
    if row is None:
        raise RuntimeError(f"Failed to load created task {tid}")
    return _row_to_task(row)


def toggle_task(conn: sqlite3.Connection, task_id: int, completed: bool) -> DailyTaskRecord | None:
    completed_at = utc_now_iso() if completed else None
    conn.execute(
        "UPDATE daily_tasks SET is_completed = ?, completed_at = ? WHERE id = ?",
        (1 if completed else 0, completed_at, task_id),
    )
    row = conn.execute("SELECT * FROM daily_tasks WHERE id = ?", (task_id,)).fetchone()
    return _row_to_task(row) if row else None


def delete_task(conn: sqlite3.Connection, task_id: int) -> bool:
    cursor = conn.execute("DELETE FROM daily_tasks WHERE id = ?", (task_id,))
    return cursor.rowcount > 0


def list_grace_passes_for_month(conn: sqlite3.Connection, month_key: str) -> list[GracePassRecord]:
    rows = conn.execute(
        "SELECT * FROM grace_passes WHERE month_key = ? ORDER BY applied_date ASC, id ASC",
        (month_key,),
    ).fetchall()
    return [
        GracePassRecord(
            id=int(r["id"]),
            month_key=str(r["month_key"]),
            applied_date=str(r["applied_date"]),
            routine_id=int(r["routine_id"]) if r["routine_id"] is not None else None,
            note=str(r["note"]),
            created_at=str(r["created_at"]),
        )
        for r in rows
    ]


def list_all_grace_passes_in_range(
    conn: sqlite3.Connection, start_date: str, end_date: str
) -> list[GracePassRecord]:
    rows = conn.execute(
        "SELECT * FROM grace_passes WHERE applied_date >= ? AND applied_date <= ?",
        (start_date, end_date),
    ).fetchall()
    return [
        GracePassRecord(
            id=int(r["id"]),
            month_key=str(r["month_key"]),
            applied_date=str(r["applied_date"]),
            routine_id=int(r["routine_id"]) if r["routine_id"] is not None else None,
            note=str(r["note"]),
            created_at=str(r["created_at"]),
        )
        for r in rows
    ]


def create_grace_pass(
    conn: sqlite3.Connection,
    *,
    applied_date: str,
    routine_id: int | None = None,
    note: str = "",
) -> GracePassRecord:
    month_key = applied_date[:7]
    now = utc_now_iso()
    cursor = conn.execute(
        """
        INSERT INTO grace_passes (month_key, applied_date, routine_id, note, created_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (month_key, applied_date, routine_id, note.strip(), now),
    )
    gid = int(cursor.lastrowid or 0)
    return GracePassRecord(
        id=gid,
        month_key=month_key,
        applied_date=applied_date,
        routine_id=routine_id,
        note=note.strip(),
        created_at=now,
    )
