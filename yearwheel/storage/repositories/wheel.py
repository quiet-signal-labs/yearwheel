"""Repository for Wheel snapshots, area scores, and Quarterly Spotlights."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from yearwheel.config import utc_now_iso


@dataclass(frozen=True)
class SnapshotRecord:
    id: int
    recorded_date: str
    month_index: int | None
    kind: str
    total_score: float
    max_possible_score: float
    reflection_note: str
    created_at: str
    scores: dict[str, float]


def _load_scores_map(
    conn: sqlite3.Connection, snapshot_ids: list[int]
) -> dict[int, dict[str, float]]:
    if not snapshot_ids:
        return {}
    placeholders = ",".join("?" for _ in snapshot_ids)
    rows = conn.execute(
        f"""
        SELECT snapshot_id, area_id, score
        FROM wheel_snapshot_scores
        WHERE snapshot_id IN ({placeholders})
        """,
        snapshot_ids,
    ).fetchall()
    mapping: dict[int, dict[str, float]] = {sid: {} for sid in snapshot_ids}
    for r in rows:
        mapping[int(r["snapshot_id"])][str(r["area_id"])] = float(r["score"])
    return mapping


def list_snapshots(conn: sqlite3.Connection) -> list[SnapshotRecord]:
    rows = conn.execute(
        "SELECT * FROM wheel_snapshots ORDER BY recorded_date ASC, id ASC"
    ).fetchall()
    ids = [int(r["id"]) for r in rows]
    scores_map = _load_scores_map(conn, ids)
    return [
        SnapshotRecord(
            id=int(r["id"]),
            recorded_date=str(r["recorded_date"]),
            month_index=int(r["month_index"]) if r["month_index"] is not None else None,
            kind=str(r["kind"]),
            total_score=float(r["total_score"]),
            max_possible_score=float(r["max_possible_score"]),
            reflection_note=str(r["reflection_note"]),
            created_at=str(r["created_at"]),
            scores=scores_map.get(int(r["id"]), {}),
        )
        for r in rows
    ]


def create_snapshot(
    conn: sqlite3.Connection,
    *,
    recorded_date: str,
    kind: str,
    scores: dict[str, float],
    max_possible_score: float,
    month_index: int | None = None,
    reflection_note: str = "",
) -> SnapshotRecord:
    now = utc_now_iso()
    total_score = round(sum(scores.values()), 2)
    cursor = conn.execute(
        """
        INSERT INTO wheel_snapshots
            (recorded_date, month_index, kind, total_score, max_possible_score, reflection_note, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            recorded_date,
            month_index,
            kind,
            total_score,
            max_possible_score,
            reflection_note.strip(),
            now,
        ),
    )
    snap_id = int(cursor.lastrowid or 0)
    for area_id, score in scores.items():
        conn.execute(
            """
            INSERT INTO wheel_snapshot_scores (snapshot_id, area_id, score)
            VALUES (?, ?, ?)
            """,
            (snap_id, area_id, score),
        )
    return SnapshotRecord(
        id=snap_id,
        recorded_date=recorded_date,
        month_index=month_index,
        kind=kind,
        total_score=total_score,
        max_possible_score=max_possible_score,
        reflection_note=reflection_note.strip(),
        created_at=now,
        scores=dict(scores),
    )


def update_snapshot_score(
    conn: sqlite3.Connection,
    *,
    snapshot_id: int,
    area_id: str,
    score: float,
) -> float:
    """Update one area score on an existing snapshot and recompute its total."""
    conn.execute(
        """
        INSERT INTO wheel_snapshot_scores (snapshot_id, area_id, score)
        VALUES (?, ?, ?)
        ON CONFLICT(snapshot_id, area_id) DO UPDATE SET score = excluded.score
        """,
        (snapshot_id, area_id, score),
    )
    row = conn.execute(
        "SELECT COALESCE(SUM(score), 0.0) AS total FROM wheel_snapshot_scores WHERE snapshot_id = ?",
        (snapshot_id,),
    ).fetchone()
    total = round(float(row["total"]) if row else 0.0, 2)
    conn.execute(
        "UPDATE wheel_snapshots SET total_score = ? WHERE id = ?",
        (total, snapshot_id),
    )
    return total


def list_spotlights(conn: sqlite3.Connection, quarter_label: str) -> list[str]:
    rows = conn.execute(
        """
        SELECT qs.area_id
        FROM quarterly_spotlights qs
        JOIN life_areas la ON la.id = qs.area_id
        WHERE qs.quarter_label = ? AND la.is_archived = 0
        ORDER BY la.sort_order ASC
        """,
        (quarter_label,),
    ).fetchall()
    return [str(r["area_id"]) for r in rows]


def set_spotlights(conn: sqlite3.Connection, quarter_label: str, area_ids: list[str]) -> list[str]:
    conn.execute("DELETE FROM quarterly_spotlights WHERE quarter_label = ?", (quarter_label,))
    for area_id in area_ids:
        conn.execute(
            "INSERT OR IGNORE INTO quarterly_spotlights (quarter_label, area_id) VALUES (?, ?)",
            (quarter_label, area_id),
        )
    return list_spotlights(conn, quarter_label)
