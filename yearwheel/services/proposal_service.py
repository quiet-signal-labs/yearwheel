"""Atomic validation and execution of user-approved AI Coach proposals.

Safety Invariant:
The AI coach never silently rewrites the user's 1-Year Vision, Quarterly WOOP
Themes, Monthly Wheel snapshots, or recurring routines. Every structural change
lands as a ``pending`` row in ``coach_proposals`` and is validated + committed
atomically here only when the user explicitly clicks Apply (or confirms on
Telegram).
"""

from __future__ import annotations

import sqlite3
from datetime import date

from yearwheel.coach.schemas import (
    GoalUpdatePayload,
    OnboardingPlanPayload,
    RoutineUpdatePayload,
    ScoreUpdatePayload,
)
from yearwheel.config import MAX_SPOTLIGHT_AREAS, local_today, quarter_label_for
from yearwheel.services import planner_service, wheel_service
from yearwheel.storage.repositories import areas as areas_repo
from yearwheel.storage.repositories import coach as coach_repo
from yearwheel.storage.repositories import goals as goals_repo
from yearwheel.storage.repositories import planner as planner_repo
from yearwheel.storage.repositories import settings as settings_repo
from yearwheel.storage.repositories import wheel as wheel_repo


def _quarter_due_date(d: date) -> str:
    q_end_month = (((d.month - 1) // 3) + 1) * 3
    last_day = 30 if q_end_month in (6, 9) else 31
    return date(d.year, q_end_month, last_day).isoformat()


def _build_area_lookup(active_areas: list[areas_repo.LifeAreaRecord]) -> dict[str, str]:
    """Map exact slugs, underscore/case variants, and display names -> canonical area_id."""
    lookup: dict[str, str] = {}
    for a in active_areas:
        lookup[a.id] = a.id
        lookup[a.id.lower()] = a.id
        lookup[a.id.replace("-", "_").lower()] = a.id
        lookup[a.name.strip().lower()] = a.id
    return lookup


def _resolve_area_id(raw: str | None, lookup: dict[str, str]) -> str | None:
    if not raw:
        return None
    cleaned = raw.strip()
    return (
        lookup.get(cleaned)
        or lookup.get(cleaned.lower())
        or lookup.get(cleaned.lower().replace(" ", "-"))
        or lookup.get(cleaned.lower().replace("_", "-"))
    )


def apply_proposal(
    conn: sqlite3.Connection,
    proposal_id: int,
    *,
    today: date | None = None,
) -> coach_repo.CoachProposalRecord:
    """Validate and atomically apply a pending coach proposal."""
    proposal = coach_repo.get_proposal(conn, proposal_id)
    if proposal is None:
        raise ValueError(f"Proposal {proposal_id} not found.")
    if proposal.status != "pending":
        raise ValueError(f"Proposal {proposal_id} is already {proposal.status}.")

    profile = settings_repo.get_profile(conn)
    ref_today = today or local_today(profile.timezone)
    q_label = quarter_label_for(ref_today)
    active_areas = areas_repo.list_life_areas(conn)
    area_lookup = _build_area_lookup(active_areas)

    if proposal.kind == "onboarding_plan":
        plan = OnboardingPlanPayload.model_validate(proposal.payload)
        scores: dict[str, float] = {a.id: 5.0 for a in active_areas}
        for raw_aid, val in plan.scores.items():
            aid = _resolve_area_id(raw_aid, area_lookup)
            if aid is not None:
                scores[aid] = wheel_service.validate_score(val)

        wheel_repo.create_snapshot(
            conn,
            recorded_date=ref_today.isoformat(),
            month_index=1,
            kind="baseline",
            scores=scores,
            max_possible_score=round(len(active_areas) * 10.0, 2),
            reflection_note="Baseline set during WOOP Onboarding Interview.",
        )

        for raw_aid, statement in plan.visions.items():
            aid = _resolve_area_id(raw_aid, area_lookup)
            if aid is not None and statement.strip():
                areas_repo.upsert_vision(
                    conn,
                    area_id=aid,
                    challenge_year=ref_today.year,
                    statement=statement,
                )

        valid_spots: list[str] = []
        for raw_aid in plan.spotlights:
            aid = _resolve_area_id(raw_aid, area_lookup)
            if aid is not None and aid not in valid_spots:
                valid_spots.append(aid)
        valid_spots = valid_spots[:MAX_SPOTLIGHT_AREAS]
        if valid_spots:
            wheel_repo.set_spotlights(conn, q_label, valid_spots)

        due_date = _quarter_due_date(ref_today)
        for idx, g in enumerate(plan.goals):
            resolved_goal_areas = [
                aid
                for raw_aid in g.area_ids
                if (aid := _resolve_area_id(raw_aid, area_lookup)) is not None
            ]
            goals_repo.create_goal(
                conn,
                quarter_label=q_label,
                due_date=due_date,
                title=g.title,
                obstacle=g.obstacle,
                if_then_plan=g.if_then_plan,
                area_ids=resolved_goal_areas,
                milestones=g.milestones,
                sort_order=idx + 1,
            )

        for idx, r in enumerate(plan.routines):
            planner_repo.create_routine(
                conn,
                title=r.title,
                section=r.section,
                cadence=r.cadence,
                weekly_target=r.weekly_target,
                area_id=_resolve_area_id(r.area_id, area_lookup),
                sort_order=idx + 1,
            )

        planner_service.materialize_routines_for_date(conn, ref_today)
        settings_repo.update_profile(
            conn,
            onboarding_status="completed",
            challenge_start=ref_today.isoformat(),
            last_active_date=ref_today.isoformat(),
        )

    elif proposal.kind == "score_update":
        upd = ScoreUpdatePayload.model_validate(proposal.payload)
        existing_snaps = wheel_repo.list_snapshots(conn)
        latest_scores = existing_snaps[-1].scores if existing_snaps else {}
        merged: dict[str, float] = {a.id: latest_scores.get(a.id, 5.0) for a in active_areas}
        for raw_aid, val in upd.scores.items():
            aid = _resolve_area_id(raw_aid, area_lookup)
            if aid is not None:
                merged[aid] = wheel_service.validate_score(val)

        challenge_start = date.fromisoformat(profile.challenge_start)
        m_idx = (
            (ref_today.year - challenge_start.year) * 12
            + (ref_today.month - challenge_start.month)
            + 1
        )
        clamped_idx = max(1, min(12, m_idx))
        wheel_repo.create_snapshot(
            conn,
            recorded_date=ref_today.isoformat(),
            month_index=clamped_idx,
            kind="monthly" if upd.is_official_monthly else "manual",
            scores=merged,
            max_possible_score=round(len(active_areas) * 10.0, 2),
            reflection_note=upd.reflection_note,
        )

    elif proposal.kind == "goal_update":
        g_upd = GoalUpdatePayload.model_validate(proposal.payload)
        if g_upd.goal_id is not None:
            updated = goals_repo.update_goal_woop(
                conn,
                goal_id=g_upd.goal_id,
                title=g_upd.title,
                obstacle=g_upd.obstacle,
                if_then_plan=g_upd.if_then_plan,
            )
            if updated is None:
                raise ValueError(f"Goal {g_upd.goal_id} not found.")
        elif g_upd.title:
            resolved_goal_areas = [
                aid
                for raw_aid in g_upd.area_ids
                if (aid := _resolve_area_id(raw_aid, area_lookup)) is not None
            ]
            goals_repo.create_goal(
                conn,
                quarter_label=q_label,
                due_date=_quarter_due_date(ref_today),
                title=g_upd.title,
                obstacle=g_upd.obstacle or "",
                if_then_plan=g_upd.if_then_plan or "",
                area_ids=resolved_goal_areas,
                milestones=g_upd.milestones,
            )
        else:
            raise ValueError("Goal update proposal requires either goal_id or title.")

    elif proposal.kind == "routine_update":
        r_upd = RoutineUpdatePayload.model_validate(proposal.payload)
        planner_repo.create_routine(
            conn,
            title=r_upd.title,
            section=r_upd.section,
            cadence=r_upd.cadence,
            weekly_target=r_upd.weekly_target,
            area_id=_resolve_area_id(r_upd.area_id, area_lookup),
        )
        planner_service.materialize_routines_for_date(conn, ref_today)

    else:
        raise ValueError(f"Unsupported proposal kind: {proposal.kind!r}")

    resolved = coach_repo.resolve_proposal(conn, proposal_id, "applied")
    if resolved is None:
        raise RuntimeError("Failed to resolve applied proposal.")
    return resolved


def dismiss_proposal(conn: sqlite3.Connection, proposal_id: int) -> coach_repo.CoachProposalRecord:
    proposal = coach_repo.get_proposal(conn, proposal_id)
    if proposal is None:
        raise ValueError(f"Proposal {proposal_id} not found.")
    resolved = coach_repo.resolve_proposal(conn, proposal_id, "dismissed")
    if resolved is None:
        raise RuntimeError("Failed to dismiss proposal.")
    return resolved
