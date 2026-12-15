"""Full local JSON & Markdown backup export for user data sovereignty."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import asdict

from yearwheel.config import utc_now_iso
from yearwheel.services import goal_service, wheel_service
from yearwheel.storage.repositories import planner as planner_repo
from yearwheel.storage.repositories import settings as settings_repo
from yearwheel.storage.repositories import wheel as wheel_repo


def export_full_json(conn: sqlite3.Connection) -> str:
    """Export all non-secret Yearwheel data as pretty JSON (never includes secrets)."""
    profile = settings_repo.get_profile(conn)
    overview = wheel_service.get_wheel_overview(conn)
    goals = goal_service.list_quarter_goals(conn, quarter_label=overview.quarter_label)
    snapshots = wheel_repo.list_snapshots(conn)
    routines = planner_repo.list_routines(conn, active_only=False)

    bundle = {
        "exported_at": utc_now_iso(),
        "profile": asdict(profile),
        "wheel_overview": asdict(overview),
        "snapshots": [asdict(s) for s in snapshots],
        "quarterly_goals": [asdict(g) for g in goals],
        "routines": [asdict(r) for r in routines],
    }
    return json.dumps(bundle, indent=2) + "\n"
