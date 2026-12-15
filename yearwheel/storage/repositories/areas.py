"""Repository for Wheel of Life areas and versioned 1-Year Vision entries."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from yearwheel.config import utc_now_iso


@dataclass(frozen=True)
class LifeAreaRecord:
    id: str
    name: str
    description: str
    color_token: str
    sort_order: int
    is_archived: bool


@dataclass(frozen=True)
class VisionRecord:
    id: int
    area_id: str
    challenge_year: int
    statement: str
    is_current: bool
    created_at: str


def list_life_areas(
    conn: sqlite3.Connection, *, include_archived: bool = False
) -> list[LifeAreaRecord]:
    query = "SELECT * FROM life_areas"
    if not include_archived:
        query += " WHERE is_archived = 0"
    query += " ORDER BY sort_order ASC, name ASC"
    rows = conn.execute(query).fetchall()
    return [
        LifeAreaRecord(
            id=str(r["id"]),
            name=str(r["name"]),
            description=str(r["description"]),
            color_token=str(r["color_token"]),
            sort_order=int(r["sort_order"]),
            is_archived=bool(r["is_archived"]),
        )
        for r in rows
    ]


def get_current_visions(conn: sqlite3.Connection) -> dict[str, VisionRecord]:
    rows = conn.execute(
        """
        SELECT * FROM vision_entries
        WHERE is_current = 1
        ORDER BY id DESC
        """
    ).fetchall()
    result: dict[str, VisionRecord] = {}
    for r in rows:
        area_id = str(r["area_id"])
        if area_id not in result:
            result[area_id] = VisionRecord(
                id=int(r["id"]),
                area_id=area_id,
                challenge_year=int(r["challenge_year"]),
                statement=str(r["statement"]),
                is_current=bool(r["is_current"]),
                created_at=str(r["created_at"]),
            )
    return result


def upsert_vision(
    conn: sqlite3.Connection,
    *,
    area_id: str,
    challenge_year: int,
    statement: str,
) -> VisionRecord:
    """Version-append a new current 1-Year Vision statement for ``area_id``."""
    now = utc_now_iso()
    conn.execute(
        "UPDATE vision_entries SET is_current = 0 WHERE area_id = ? AND is_current = 1",
        (area_id,),
    )
    cursor = conn.execute(
        """
        INSERT INTO vision_entries (area_id, challenge_year, statement, is_current, created_at)
        VALUES (?, ?, ?, 1, ?)
        """,
        (area_id, challenge_year, statement.strip(), now),
    )
    entry_id = int(cursor.lastrowid or 0)
    return VisionRecord(
        id=entry_id,
        area_id=area_id,
        challenge_year=challenge_year,
        statement=statement.strip(),
        is_current=True,
        created_at=now,
    )
