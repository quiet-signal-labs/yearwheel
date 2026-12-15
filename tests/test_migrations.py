"""Tests for SQLite WAL setup, idempotent migrations, and default seeding."""

from __future__ import annotations

from pathlib import Path

from yearwheel.storage.db import Database
from yearwheel.storage.migrations import run_migrations
from yearwheel.storage.repositories import areas as areas_repo
from yearwheel.storage.repositories import settings as settings_repo


def test_migrations_are_idempotent_and_seed_defaults(tmp_path: Path) -> None:
    db = Database(tmp_path / "test.db")
    first = run_migrations(db)
    second = run_migrations(db)

    assert first == ["001_initial"]
    assert second == []

    with db.session() as conn:
        profile = settings_repo.get_profile(conn)
        areas = areas_repo.list_life_areas(conn)

    assert len(areas) == 11
    assert profile.monthly_grace_quota == 2
    assert profile.voice_provider == "local_kokoro"
    assert profile.cadence_state == "normal"
