"""Fictional 6-month demo dataset seeder for ``yearwheel demo``.

Zero real personal data: every entry represents a realistic fictional 1-year
fulfillment challenge so anyone evaluating the repository can explore the Wheel,
12-Month Trajectory, WOOP Themes, Daily Planner, Flexible Streaks, and Grace
Passes in 5 seconds.
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta

from yearwheel.config import local_today, quarter_label_for
from yearwheel.storage.repositories import areas as areas_repo
from yearwheel.storage.repositories import goals as goals_repo
from yearwheel.storage.repositories import planner as planner_repo
from yearwheel.storage.repositories import settings as settings_repo
from yearwheel.storage.repositories import wheel as wheel_repo

DEMO_VISIONS: dict[str, str] = {
    "health-fitness": "Train 4x/week consistently, sleep 7.5+ hours, and feel physically strong and unhurried.",
    "family-friends": "Weekly dinner with family and a close circle of 5 friends I see every month.",
    "love-romance": "Present, intentional dating that grows into a grounded, joyful partnership.",
    "fun-recreation": "Three weekend trips this year and one offline hobby purely for joy.",
    "spirituality": "Ten quiet minutes every morning—breathwork, gratitude, and stillness before screens.",
    "energetics": "Calm, high-energy days where people around me notice I feel lighter and sharper.",
    "self-worth": "Keep the small promises I make to myself; share my work publicly without dread.",
    "physical-environment": "A sunlit, uncluttered home desk and living space that restores focus.",
    "career": "Lead an independent studio shipping thoughtful tools people genuinely love using.",
    "finance-wealth": "Zero consumer debt, 12-month runway, and automated monthly investing.",
    "contribution-purpose": "Teach openly through open-source tools and mentor two builders every quarter.",
}

DEMO_MONTH_SCORES: list[tuple[int, str, dict[str, float], str]] = [
    (
        1,
        "baseline",
        {
            "health-fitness": 4.5,
            "family-friends": 4.5,
            "love-romance": 2.5,
            "fun-recreation": 3.0,
            "spirituality": 2.5,
            "energetics": 4.0,
            "self-worth": 5.0,
            "physical-environment": 6.0,
            "career": 7.0,
            "finance-wealth": 6.0,
            "contribution-purpose": 3.0,
        },
        "Baseline month. Honest 0-10 audit across all 11 areas; chose Health, Love, and Contribution as focus areas.",
    ),
    (
        2,
        "monthly",
        {
            "health-fitness": 5.5,
            "family-friends": 5.0,
            "love-romance": 3.0,
            "fun-recreation": 3.5,
            "spirituality": 4.0,
            "energetics": 4.5,
            "self-worth": 5.5,
            "physical-environment": 6.5,
            "career": 7.0,
            "finance-wealth": 6.0,
            "contribution-purpose": 3.0,
        },
        "Morning walk + stillness clicked quickly. First 14-day streak without feeling rigid.",
    ),
    (
        3,
        "monthly",
        {
            "health-fitness": 6.0,
            "family-friends": 5.5,
            "love-romance": 3.5,
            "fun-recreation": 4.5,
            "spirituality": 4.5,
            "energetics": 5.5,
            "self-worth": 6.0,
            "physical-environment": 6.5,
            "career": 7.5,
            "finance-wealth": 6.5,
            "contribution-purpose": 3.5,
        },
        "Used 1 Grace Pass during a busy travel week instead of quitting—kept momentum straight into Month 4.",
    ),
    (
        4,
        "monthly",
        {
            "health-fitness": 6.5,
            "family-friends": 6.0,
            "love-romance": 4.5,
            "fun-recreation": 5.0,
            "spirituality": 5.0,
            "energetics": 6.0,
            "self-worth": 6.5,
            "physical-environment": 7.0,
            "career": 7.5,
            "finance-wealth": 7.0,
            "contribution-purpose": 4.5,
        },
        "Hosted first home dinner with friends and locked in 4x/week workouts.",
    ),
    (
        5,
        "monthly",
        {
            "health-fitness": 7.0,
            "family-friends": 6.5,
            "love-romance": 5.0,
            "fun-recreation": 6.0,
            "spirituality": 5.5,
            "energetics": 6.5,
            "self-worth": 6.5,
            "physical-environment": 7.5,
            "career": 8.0,
            "finance-wealth": 7.0,
            "contribution-purpose": 5.0,
        },
        "Strong lift in Energetics and Family. Contribution still dips on busy Thursdays.",
    ),
    (
        6,
        "monthly",
        {
            "health-fitness": 7.5,
            "family-friends": 7.0,
            "love-romance": 5.5,
            "fun-recreation": 6.5,
            "spirituality": 6.0,
            "energetics": 7.0,
            "self-worth": 7.0,
            "physical-environment": 7.5,
            "career": 8.0,
            "finance-wealth": 7.5,
            "contribution-purpose": 5.5,
        },
        "Mid-year checkpoint! Up +24.5 pts since Month 1. Moving Contribution writing trigger to Friday mornings.",
    ),
]


def _shift_month_start(anchor: date, months_back: int) -> date:
    total = (anchor.year * 12 + (anchor.month - 1)) - months_back
    return date(total // 12, (total % 12) + 1, 1)


def seed_demo_data(conn: sqlite3.Connection, *, today: date | None = None) -> None:
    """Populate a fresh database with a rich fictional 6-month Yearwheel journey."""
    ref_today = today or local_today("UTC")
    challenge_start = _shift_month_start(ref_today, 5)
    q_label = quarter_label_for(ref_today)

    settings_repo.update_profile(
        conn,
        display_name="Alex (Demo)",
        challenge_title=f"{ref_today.year} · 1-Year Fulfillment Challenge",
        challenge_start=challenge_start.isoformat(),
        onboarding_status="completed",
        last_active_date=ref_today.isoformat(),
    )

    for area_id, statement in DEMO_VISIONS.items():
        areas_repo.upsert_vision(
            conn,
            area_id=area_id,
            challenge_year=ref_today.year,
            statement=statement,
        )

    for month_idx, kind, scores, note in DEMO_MONTH_SCORES:
        snap_date = _shift_month_start(ref_today, 6 - month_idx)
        if month_idx == 6:
            snap_date = ref_today
        wheel_repo.create_snapshot(
            conn,
            recorded_date=snap_date.isoformat(),
            month_index=month_idx,
            kind=kind,
            scores=scores,
            max_possible_score=110.0,
            reflection_note=note,
        )

    wheel_repo.set_spotlights(
        conn,
        q_label,
        ["health-fitness", "love-romance", "contribution-purpose"],
    )

    # Quarter end date
    q_end_month = (((ref_today.month - 1) // 3) + 1) * 3
    q_due = date(ref_today.year, q_end_month, 30 if q_end_month in (6, 9) else 31).isoformat()

    g1 = goals_repo.create_goal(
        conn,
        quarter_label=q_label,
        due_date=q_due,
        title="1. Keep small promises",
        obstacle="Skipping workouts when afternoon work runs past 5 PM.",
        if_then_plan="If it is 5:00 PM and I am still at my desk, I close my laptop and do 15 minutes at the gym.",
        area_ids=["health-fitness", "spirituality", "self-worth"],
        milestones=[
            "Move 20+ min, 4x/week for 10 of 12 weeks",
            "10 min morning stillness before opening phone",
            "Complete all 12 Sunday reviews this quarter",
        ],
        sort_order=1,
    )
    goals_repo.toggle_milestone(conn, g1.milestones[0].id, True)
    goals_repo.toggle_milestone(conn, g1.milestones[1].id, True)

    g2 = goals_repo.create_goal(
        conn,
        quarter_label=q_label,
        due_date=q_due,
        title="2. Invest in real people",
        obstacle="Defaulting to working solo at coffee shops on weekends.",
        if_then_plan="If Friday has no plans by Wednesday noon, I invite a friend or RSVP to one dinner.",
        area_ids=["love-romance", "family-friends", "fun-recreation"],
        milestones=[
            "Host 1 home dinner each month",
            "Go on 3 intentional first dates",
            "Take 1 three-day coastal mini-trip",
        ],
        sort_order=2,
    )
    goals_repo.toggle_milestone(conn, g2.milestones[0].id, True)
    goals_repo.toggle_milestone(conn, g2.milestones[1].id, True)

    g3 = goals_repo.create_goal(
        conn,
        quarter_label=q_label,
        due_date=q_due,
        title="3. Build & teach in the open",
        obstacle="Perfectionism and Thursday afternoon meeting fatigue.",
        if_then_plan="If Thursday fills up, I write a 3-sentence build-in-public note Friday at 8:30 AM with coffee.",
        area_ids=["contribution-purpose", "career", "finance-wealth"],
        milestones=[
            "Ship Yearwheel v1 open-source release",
            "Publish 8 short build-in-public notes",
        ],
        sort_order=3,
    )
    goals_repo.toggle_milestone(conn, g3.milestones[1].id, True)

    # Routines linked to areas & goals (drives streaks + Habit -> Wheel correlations)
    r_still = planner_repo.create_routine(
        conn,
        title="10 min stillness & gratitude note",
        section="morning",
        cadence="daily",
        area_id="spirituality",
        goal_id=g1.id,
        sort_order=1,
    )
    r_walk = planner_repo.create_routine(
        conn,
        title="30 min sunlit morning walk",
        section="morning",
        cadence="daily",
        area_id="health-fitness",
        goal_id=g1.id,
        sort_order=2,
    )
    r_deep = planner_repo.create_routine(
        conn,
        title="Deep work block (9am - 12pm)",
        section="morning",
        cadence="weekdays",
        days_of_week=[0, 1, 2, 3, 4],
        area_id="career",
        goal_id=g3.id,
        sort_order=3,
    )
    r_gym = planner_repo.create_routine(
        conn,
        title="Strength session · 40 min",
        section="midday",
        cadence="weekly_target",
        weekly_target=4,
        area_id="health-fitness",
        goal_id=g1.id,
        sort_order=4,
    )
    r_write = planner_repo.create_routine(
        conn,
        title="20 min build-in-public draft",
        section="midday",
        cadence="weekly_target",
        weekly_target=3,
        area_id="contribution-purpose",
        goal_id=g3.id,
        sort_order=5,
    )
    r_screens = planner_repo.create_routine(
        conn,
        title="No screens after 10:00 PM",
        section="evening",
        cadence="daily",
        area_id="energetics",
        goal_id=g1.id,
        sort_order=6,
    )
    r_checkin = planner_repo.create_routine(
        conn,
        title="2-minute evening check-in",
        section="evening",
        cadence="daily",
        area_id="self-worth",
        goal_id=g1.id,
        sort_order=7,
    )

    # Seed 20 days of realistic history so streaks and 30-day Habit -> Wheel correlations shine!
    for days_ago in range(20, 0, -1):
        d = ref_today - timedelta(days=days_ago)
        d_str = d.isoformat()
        planner_repo.create_task(
            conn,
            task_date=d_str,
            section="morning",
            title=r_still.title,
            routine_id=r_still.id,
            area_id=r_still.area_id,
            goal_id=r_still.goal_id,
            is_completed=days_ago <= 11 or days_ago % 4 != 0,
            sort_order=1,
        )
        planner_repo.create_task(
            conn,
            task_date=d_str,
            section="morning",
            title=r_walk.title,
            routine_id=r_walk.id,
            area_id=r_walk.area_id,
            goal_id=r_walk.goal_id,
            is_completed=days_ago <= 9 or days_ago % 5 != 0,
            sort_order=2,
        )
        if d.weekday() < 5:
            planner_repo.create_task(
                conn,
                task_date=d_str,
                section="morning",
                title=r_deep.title,
                routine_id=r_deep.id,
                area_id=r_deep.area_id,
                goal_id=r_deep.goal_id,
                is_completed=days_ago <= 8,
                sort_order=3,
            )
        planner_repo.create_task(
            conn,
            task_date=d_str,
            section="midday",
            title=r_gym.title,
            routine_id=r_gym.id,
            area_id=r_gym.area_id,
            goal_id=r_gym.goal_id,
            is_completed=d.weekday() in (0, 2, 4, 5),
            sort_order=4,
        )
        planner_repo.create_task(
            conn,
            task_date=d_str,
            section="midday",
            title=r_write.title,
            routine_id=r_write.id,
            area_id=r_write.area_id,
            goal_id=r_write.goal_id,
            is_completed=days_ago in (3, 9, 16),
            sort_order=5,
        )
        planner_repo.create_task(
            conn,
            task_date=d_str,
            section="evening",
            title=r_screens.title,
            routine_id=r_screens.id,
            area_id=r_screens.area_id,
            goal_id=r_screens.goal_id,
            is_completed=days_ago <= 7 or days_ago % 3 != 0,
            sort_order=6,
        )
        planner_repo.create_task(
            conn,
            task_date=d_str,
            section="evening",
            title=r_checkin.title,
            routine_id=r_checkin.id,
            area_id=r_checkin.area_id,
            goal_id=r_checkin.goal_id,
            is_completed=days_ago <= 14,
            sort_order=7,
        )

    # Seed today's tasks (partially checked off for instant lived-in feel)
    today_str = ref_today.isoformat()
    planner_repo.create_task(
        conn,
        task_date=today_str,
        section="today",
        title="Draft 1 short build-in-public note (20 min)",
        area_id="contribution-purpose",
        goal_id=g3.id,
        is_completed=False,
        sort_order=0,
    )
    planner_repo.create_task(
        conn,
        task_date=today_str,
        section="today",
        title="Confirm Thursday dinner reservation with friends",
        area_id="family-friends",
        goal_id=g2.id,
        is_completed=True,
        sort_order=1,
    )
    planner_repo.create_task(
        conn,
        task_date=today_str,
        section="morning",
        title=r_still.title,
        routine_id=r_still.id,
        area_id=r_still.area_id,
        goal_id=r_still.goal_id,
        is_completed=True,
        sort_order=1,
    )
    planner_repo.create_task(
        conn,
        task_date=today_str,
        section="morning",
        title=r_walk.title,
        routine_id=r_walk.id,
        area_id=r_walk.area_id,
        goal_id=r_walk.goal_id,
        is_completed=True,
        sort_order=2,
    )
    if ref_today.weekday() < 5:
        planner_repo.create_task(
            conn,
            task_date=today_str,
            section="morning",
            title=r_deep.title,
            routine_id=r_deep.id,
            area_id=r_deep.area_id,
            goal_id=r_deep.goal_id,
            is_completed=False,
            sort_order=3,
        )
    planner_repo.create_task(
        conn,
        task_date=today_str,
        section="midday",
        title=r_gym.title,
        routine_id=r_gym.id,
        area_id=r_gym.area_id,
        goal_id=r_gym.goal_id,
        is_completed=False,
        sort_order=4,
    )
    planner_repo.create_task(
        conn,
        task_date=today_str,
        section="midday",
        title=r_write.title,
        routine_id=r_write.id,
        area_id=r_write.area_id,
        goal_id=r_write.goal_id,
        is_completed=False,
        sort_order=5,
    )
    planner_repo.create_task(
        conn,
        task_date=today_str,
        section="evening",
        title=r_screens.title,
        routine_id=r_screens.id,
        area_id=r_screens.area_id,
        goal_id=r_screens.goal_id,
        is_completed=False,
        sort_order=6,
    )
    planner_repo.create_task(
        conn,
        task_date=today_str,
        section="evening",
        title=r_checkin.title,
        routine_id=r_checkin.id,
        area_id=r_checkin.area_id,
        goal_id=r_checkin.goal_id,
        is_completed=False,
        sort_order=7,
    )

    # Coming Up items
    planner_repo.create_task(
        conn,
        task_date=(ref_today + timedelta(days=2)).isoformat(),
        section="today",
        title="Dinner with Maya & Sam",
        area_id="family-friends",
        goal_id=g2.id,
    )
    planner_repo.create_task(
        conn,
        task_date=(ref_today + timedelta(days=5)).isoformat(),
        section="today",
        title="Sunday Weekly Review + Buddy Card",
        area_id="self-worth",
    )
    planner_repo.create_task(
        conn,
        task_date=(ref_today + timedelta(days=14)).isoformat(),
        section="today",
        title="Month 7 Wheel Re-Score",
        area_id="contribution-purpose",
    )
