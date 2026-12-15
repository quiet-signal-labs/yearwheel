"""Tests for Daily Planner, Flexible Streaks, Grace Passes, and Fresh Start."""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from yearwheel.services import planner_service
from yearwheel.storage.db import Database
from yearwheel.storage.repositories import planner as planner_repo
from yearwheel.storage.repositories import settings as settings_repo


def test_grace_pass_preserves_streak_and_enforces_monthly_quota(db: Database) -> None:
    today = date(2027, 6, 15)
    with db.session() as conn:
        routine = planner_repo.create_routine(
            conn,
            title="Morning walk",
            section="morning",
            cadence="daily",
            area_id="health-fitness",
        )
        # Completed on Jun 11, 12, 13; MISSED Jun 14; completed Jun 15.
        for d in (date(2027, 6, 11), date(2027, 6, 12), date(2027, 6, 13), today):
            planner_repo.create_task(
                conn,
                task_date=d.isoformat(),
                section="morning",
                title=routine.title,
                routine_id=routine.id,
                area_id=routine.area_id,
                is_completed=True,
            )

        # Without a Grace Pass on Jun 14, streak is only 1 day (Jun 15).
        before = planner_service.get_planner_day(conn, selected_date=today, today=today)
        assert before.sections["morning"][0].streak_days == 1

        # Apply 1 Grace Pass on Jun 14 -> streak bridges seamlessly to 4 completed days!
        status1 = planner_service.apply_grace_pass(
            conn, applied_date=date(2027, 6, 14), today=today
        )
        assert status1.used == 1
        assert status1.remaining == 1

        after = planner_service.get_planner_day(conn, selected_date=today, today=today)
        assert after.sections["morning"][0].streak_days == 4

        # Second Grace Pass in same month succeeds; third is blocked by quota (2/month).
        status2 = planner_service.apply_grace_pass(
            conn, applied_date=date(2027, 6, 10), today=today
        )
        assert status2.remaining == 0

        with pytest.raises(ValueError, match="monthly Grace Passes"):
            planner_service.apply_grace_pass(conn, applied_date=date(2027, 6, 9), today=today)


def test_fresh_start_banner_triggers_after_four_quiet_days(db: Database) -> None:
    today = date(2027, 6, 15)
    with db.session() as conn:
        settings_repo.update_profile(conn, last_active_date=(today - timedelta(days=5)).isoformat())
        day_view = planner_service.get_planner_day(conn, selected_date=today, today=today)
        assert day_view.fresh_start.show is True
        assert day_view.fresh_start.days_away == 5

        planner_service.acknowledge_fresh_start(conn, today=today)
        cleared = planner_service.get_planner_day(conn, selected_date=today, today=today)
        assert cleared.fresh_start.show is False


def test_weekly_target_routine_tracks_x_of_y_progress(db: Database) -> None:
    # Tuesday Jun 15, 2027; Sunday is Jun 13.
    today = date(2027, 6, 15)
    with db.session() as conn:
        gym = planner_repo.create_routine(
            conn,
            title="Strength session",
            section="midday",
            cadence="weekly_target",
            weekly_target=4,
            area_id="health-fitness",
        )
        for d in (date(2027, 6, 13), date(2027, 6, 14)):
            planner_repo.create_task(
                conn,
                task_date=d.isoformat(),
                section="midday",
                title=gym.title,
                routine_id=gym.id,
                is_completed=True,
            )
        view = planner_service.get_planner_day(conn, selected_date=today, today=today)
        gym_task = view.sections["midday"][0]
        assert gym_task.weekly_completed == 2
        assert gym_task.weekly_target == 4
        assert gym_task.badge_label == "2 of 4 this wk"
