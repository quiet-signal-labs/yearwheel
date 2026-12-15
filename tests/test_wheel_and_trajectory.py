"""Tests for Wheel of Life scoring, 12-Month Trajectory, and Spotlight limits."""

from __future__ import annotations

from datetime import date

import pytest

from yearwheel.services import wheel_service
from yearwheel.storage.db import Database
from yearwheel.storage.repositories import areas as areas_repo
from yearwheel.storage.repositories import settings as settings_repo


def test_score_validation_rejects_invalid_increments() -> None:
    assert wheel_service.validate_score(7.5) == 7.5
    assert wheel_service.validate_score(0.0) == 0.0
    assert wheel_service.validate_score(10.0) == 10.0

    with pytest.raises(ValueError):
        wheel_service.validate_score(10.5)
    with pytest.raises(ValueError):
        wheel_service.validate_score(-0.5)
    with pytest.raises(ValueError):
        wheel_service.validate_score(6.3)


def test_spotlight_guardrail_enforces_max_three_areas(db: Database) -> None:
    today = date(2027, 4, 15)
    with db.session() as conn:
        saved = wheel_service.set_quarter_spotlights(
            conn,
            area_ids=["health-fitness", "love-romance", "contribution-purpose"],
            today=today,
        )
        assert len(saved) == 3

        with pytest.raises(ValueError, match="at most 3"):
            wheel_service.set_quarter_spotlights(
                conn,
                area_ids=[
                    "health-fitness",
                    "love-romance",
                    "contribution-purpose",
                    "career",
                ],
                today=today,
            )


def test_update_score_and_vision_versioning(db: Database) -> None:
    today = date(2027, 2, 10)
    with db.session() as conn:
        overview = wheel_service.update_area_score(
            conn, area_id="health-fitness", score=8.0, today=today
        )
        assert overview.max_possible_score == 110.0
        assert len(overview.trajectory) == 12
        health = next(a for a in overview.areas if a.id == "health-fitness")
        assert health.current_score == 8.0

        areas_repo.upsert_vision(
            conn, area_id="health-fitness", challenge_year=2027, statement="First vision"
        )
        areas_repo.upsert_vision(
            conn, area_id="health-fitness", challenge_year=2027, statement="Updated vision"
        )
        visions = areas_repo.get_current_visions(conn)
        assert visions["health-fitness"].statement == "Updated vision"


def test_updating_score_on_new_date_preserves_prior_snapshot_history(db: Database) -> None:
    day1 = date(2027, 1, 15)
    day2 = date(2027, 2, 15)
    with db.session() as conn:
        wheel_service.update_area_score(conn, area_id="health-fitness", score=4.0, today=day1)
        # Re-adjusting same day updates Jan 15 in place (still 1 snapshot)
        wheel_service.update_area_score(conn, area_id="health-fitness", score=4.5, today=day1)
        # Adjusting on Feb 15 creates a new snapshot and preserves Jan 15 baseline = 4.5
        overview = wheel_service.update_area_score(
            conn, area_id="health-fitness", score=7.0, today=day2
        )
        health = next(a for a in overview.areas if a.id == "health-fitness")
        assert health.baseline_score == 4.5
        assert health.current_score == 7.0
        assert health.delta == 2.5


def test_pulse_spike_is_smoothed_on_monthly_trajectory(db: Database) -> None:
    day1 = date(2027, 1, 1)
    day2 = date(2027, 1, 12)
    with db.session() as conn:
        settings_repo.update_profile(conn, challenge_start=day1.isoformat())
        # Month 1 baseline = 55.0 (all 11 areas at 5.0)
        base = wheel_service.update_area_score(conn, area_id="love-romance", score=5.0, today=day1)
        assert base.trajectory[0].score == 55.0

        # Sudden rough day logged as a single-day pulse (5.0 -> 0.0, total = 50.0)
        after = wheel_service.update_area_score(
            conn, area_id="love-romance", score=0.0, kind="pulse", today=day2
        )
        # Raw current score reflects honest 0.0, while Month 1 weighted trajectory
        # smooths (55*2.0 + 50*0.5) / 2.5 = 54.0 instead of crashing straight to 50.0.
        love = next(a for a in after.areas if a.id == "love-romance")
        assert love.current_score == 0.0
        assert after.trajectory[0].score == 54.0
