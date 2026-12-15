"""Forward-only SQLite migration runner and initial default seeding."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from yearwheel.config import DEFAULT_LIFE_AREAS, local_today, utc_now_iso
from yearwheel.storage.db import Database

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations_sql"


def _ensure_migrations_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version     TEXT PRIMARY KEY,
            applied_at  TEXT NOT NULL
        );
        """
    )


def _applied_versions(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute("SELECT version FROM schema_migrations").fetchall()
    return {str(row["version"]) for row in rows}


def _seed_defaults(conn: sqlite3.Connection) -> None:
    """Seed single-user profile, 11 default Wheel areas, and default schedules once."""
    now = utc_now_iso()
    today_str = local_today("UTC").isoformat()

    conn.execute(
        """
        INSERT OR IGNORE INTO profile (id, challenge_start, last_active_date, created_at, updated_at)
        VALUES (1, ?, ?, ?, ?)
        """,
        (today_str, today_str, now, now),
    )

    for area in DEFAULT_LIFE_AREAS:
        conn.execute(
            """
            INSERT OR IGNORE INTO life_areas (id, name, description, sort_order, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (area.id, area.name, area.description, area.sort_order, now),
        )

    default_schedules = [
        ("daily_morning", 1, "telegram", "08:00", None, None),
        ("daily_evening", 1, "telegram", "20:30", None, None),
        ("weekly", 1, "telegram", "18:00", 6, None),
        ("monthly", 1, "telegram", "09:00", None, 1),
    ]
    for kind, enabled, channel, time_local, dow, dom in default_schedules:
        conn.execute(
            """
            INSERT OR IGNORE INTO checkin_schedules
                (kind, enabled, channel, time_local, day_of_week, day_of_month)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (kind, enabled, channel, time_local, dow, dom),
        )


def run_migrations(db: Database) -> list[str]:
    """Apply any pending SQL migrations in filename order and seed defaults."""
    newly_applied: list[str] = []
    sql_files = sorted(MIGRATIONS_DIR.glob("*.sql"))

    with db.session() as conn:
        _ensure_migrations_table(conn)
        applied = _applied_versions(conn)
        for sql_file in sql_files:
            version = sql_file.stem
            if version in applied:
                continue
            script = sql_file.read_text(encoding="utf-8")
            conn.executescript(script)
            # Re-enable foreign keys after executescript resets pragmas in some builds.
            conn.execute("PRAGMA foreign_keys = ON;")
            conn.execute(
                "INSERT INTO schema_migrations (version, applied_at) VALUES (?, ?)",
                (version, utc_now_iso()),
            )
            newly_applied.append(version)
        _seed_defaults(conn)

    return newly_applied
