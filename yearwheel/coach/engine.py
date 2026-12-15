"""Agentic Life Coach engine: context assembly, prompt rendering, and two-tier execution.

Behavioral Basis (see RESEARCH.md):
- Autonomy-Supportive Framing (§5): Every coaching turn uses Deci & Ryan SDT
  choice-based framing loaded from editable Markdown prompts.
- Two-Tier Trust Rule (SPEC.md §7.1): Low-stakes daily actions (checking off
  today's tasks, adding today's tasks, spending a Grace Pass when requested)
  execute immediately through the shared deterministic service layer; structural
  plan edits (Vision, WOOP Themes, Monthly Wheel snapshots, Onboarding) create a
  pending Proposal Card requiring explicit user approval.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date
from pathlib import Path

from yearwheel.brain.base import BrainRequest
from yearwheel.brain.router import BrainRouter
from yearwheel.coach.schemas import CoachTurnOutput, parse_coach_output
from yearwheel.config import local_today
from yearwheel.home import REPO_ROOT
from yearwheel.services import (
    goal_service,
    insights_service,
    planner_service,
    proposal_service,
    wheel_service,
)
from yearwheel.storage.db import Database
from yearwheel.storage.repositories import areas as areas_repo
from yearwheel.storage.repositories import coach as coach_repo
from yearwheel.storage.repositories import planner as planner_repo
from yearwheel.storage.repositories import settings as settings_repo

TONE_GUIDANCE: dict[str, str] = {
    "warm_mentor": (
        "Tone: Warm Mentor — empathetic, grounded, encouraging, notices small wins first, "
        "always ends difficult moments with two gentle, doable choices."
    ),
    "direct_accountability": (
        "Tone: Direct Accountability — crisp, candid, respectful, names avoided patterns plainly "
        "without shaming, always offers two concrete options so the user stays in control."
    ),
    "calm_stoic": (
        "Tone: Calm Stoic — unhurried, reflective, focuses on what is within the user's control "
        "today, serene phrasing with zero hype."
    ),
}

THREAD_PROMPT_FILES: dict[str, str] = {
    "onboarding": "onboarding_interview.md",
    "daily": "daily_checkin.md",
    "weekly": "weekly_review.md",
    "monthly": "monthly_wheel.md",
}


@dataclass(frozen=True)
class ExecutedActionSummary:
    completed_tasks: list[str]
    uncompleted_tasks: list[str]
    added_tasks: list[str]
    grace_pass_applied: bool
    applied_proposals: list[str]
    dismissed_proposals: list[str]


@dataclass(frozen=True)
class CoachTurnResult:
    user_message: coach_repo.CoachMessageRecord
    assistant_message: coach_repo.CoachMessageRecord
    executed: ExecutedActionSummary
    proposal: coach_repo.CoachProposalRecord | None


def _load_prompt_text(filename: str, *, home_dir: Path | None = None) -> str:
    candidates = []
    if home_dir is not None:
        candidates.append(home_dir / "prompts" / filename)
    candidates.append(REPO_ROOT / "prompts" / filename)
    for path in candidates:
        if path.is_file():
            return path.read_text(encoding="utf-8")
    return ""


def _build_context_snapshot(conn: sqlite3.Connection, ref_today: date) -> str:
    overview = wheel_service.get_wheel_overview(conn, today=ref_today)
    goals = goal_service.list_quarter_goals(
        conn, quarter_label=overview.quarter_label, today=ref_today
    )
    day = planner_service.get_planner_day(conn, selected_date=ref_today, today=ref_today)
    insights = insights_service.compute_insights(conn, today=ref_today)

    lines: list[str] = [
        f"Today: {day.weekday_label} ({day.selected_date}) | Month {overview.current_month_index} of 12 | Quarter: {overview.quarter_label}",
        f"Composite Wheel Score: {overview.total_score:g}/{overview.max_possible_score:g} (delta since Month 1: {overview.delta_total:+g})",
        f"Monthly Grace Passes remaining: {day.grace_reserves.remaining}/{day.grace_reserves.quota}",
        "",
        "Wheel Areas (slug | name | score | baseline | spotlight):",
    ]
    for a in overview.areas:
        tag = "SPOTLIGHT" if a.is_spotlight else "maintain"
        lines.append(
            f"- {a.id} | {a.name} | {a.current_score:g} (base {a.baseline_score:g}) | {tag}"
        )

    if goals:
        lines.append("")
        lines.append(f"{overview.quarter_label} WOOP Themes:")
        for g in goals:
            lines.append(
                f"- [goal_id={g.id}] {g.title} ({g.completed_count}/{g.total_count} milestones) | "
                f"Obstacle: {g.obstacle or 'none'} | If-Then: {g.if_then_plan or 'none'}"
            )

    lines.append("")
    lines.append("Today's Tasks (use exact integer id for complete_task_ids):")
    for sec_key, tasks in day.sections.items():
        for t in tasks:
            mark = "DONE" if t.is_completed else "OPEN"
            extra = f" ({t.badge_label})" if t.badge_label else ""
            lines.append(f"- [id={t.id}] [{mark}] ({sec_key}) {t.title}{extra}")

    if insights.correlations:
        lines.append("")
        lines.append("30-Day Habit -> Wheel Signals:")
        for c in insights.correlations:
            lines.append(f"- {c.text}")

    pending_proposals = coach_repo.list_proposals(conn, status="pending", limit=5)
    if pending_proposals:
        lines.append("")
        lines.append(
            "Pending Proposals (use exact integer proposal_id in approve_proposal_ids or dismiss_proposal_ids if user confirms/rejects verbally):"
        )
        for p in pending_proposals:
            lines.append(f"- [proposal_id={p.id}] ({p.kind}) {p.summary}")

    return "\n".join(lines)


def _execute_safe_daily_actions(
    conn: sqlite3.Connection,
    output: CoachTurnOutput,
    ref_today: date,
) -> ExecutedActionSummary:
    """Apply validated low-stakes daily actions through shared deterministic repos."""
    today_str = ref_today.isoformat()
    today_tasks = {t.id: t for t in planner_repo.list_tasks_for_date(conn, today_str)}
    valid_areas = {a.id for a in areas_repo.list_life_areas(conn)}

    completed: list[str] = []
    for tid in output.actions.complete_task_ids:
        if tid in today_tasks and not today_tasks[tid].is_completed:
            planner_repo.toggle_task(conn, tid, True)
            completed.append(today_tasks[tid].title)

    uncompleted: list[str] = []
    for tid in output.actions.uncomplete_task_ids:
        if tid in today_tasks and today_tasks[tid].is_completed:
            planner_repo.toggle_task(conn, tid, False)
            uncompleted.append(today_tasks[tid].title)

    added: list[str] = []
    for item in output.actions.add_tasks[:5]:
        area_id = item.area_id if item.area_id in valid_areas else None
        created = planner_repo.create_task(
            conn,
            task_date=today_str,
            section=item.section,
            title=item.title,
            area_id=area_id,
        )
        added.append(created.title)

    grace_applied = False
    if output.actions.apply_grace_pass:
        try:
            planner_service.apply_grace_pass(
                conn,
                applied_date=ref_today,
                note="Applied via Coach",
                today=ref_today,
            )
            grace_applied = True
        except ValueError:
            grace_applied = False

    applied_proposals: list[str] = []
    for pid in output.actions.approve_proposal_ids:
        try:
            resolved = proposal_service.apply_proposal(conn, pid, today=ref_today)
            applied_proposals.append(resolved.summary)
        except ValueError:
            continue

    dismissed_proposals: list[str] = []
    for pid in output.actions.dismiss_proposal_ids:
        try:
            resolved = proposal_service.dismiss_proposal(conn, pid)
            dismissed_proposals.append(resolved.summary)
        except ValueError:
            continue

    return ExecutedActionSummary(
        completed_tasks=completed,
        uncompleted_tasks=uncompleted,
        added_tasks=added,
        grace_pass_applied=grace_applied,
        applied_proposals=applied_proposals,
        dismissed_proposals=dismissed_proposals,
    )


class CoachEngine:
    """Orchestrates conversational coaching turns over SQLite + BrainRouter."""

    def __init__(self, db: Database, brain: BrainRouter, *, home_dir: Path | None = None) -> None:
        self._db = db
        self._brain = brain
        self._home_dir = home_dir

    async def handle_message(
        self,
        *,
        user_text: str,
        channel: str = "web",
        thread_kind: str = "general",
        today: date | None = None,
    ) -> CoachTurnResult:
        with self._db.session() as conn:
            profile = settings_repo.get_profile(conn)
            ref_today = today or local_today(profile.timezone)
            # Auto-detect fresh users: if no onboarding is completed and no goals/snapshots
            # exist yet, automatically run in WOOP onboarding mode without requiring a tab.
            is_fresh_user = (
                profile.onboarding_status != "completed"
                and not goal_service.list_quarter_goals(conn, today=ref_today)
            )
            effective_mode = "onboarding" if is_fresh_user else thread_kind
            if effective_mode == "onboarding" and profile.onboarding_status == "not_started":
                settings_repo.update_profile(conn, onboarding_status="in_progress")

            user_msg = coach_repo.add_message(
                conn,
                channel=channel,
                thread_kind="coach",
                role="user",
                content=user_text,
            )
            transcript_limit = 40 if effective_mode == "onboarding" else 20
            recent = coach_repo.list_messages(conn, limit=transcript_limit)
            context_block = _build_context_snapshot(conn, ref_today)
            tone_key = profile.coach_tone

        base_sys = _load_prompt_text("coach_system.md", home_dir=self._home_dir)
        tone_text = TONE_GUIDANCE.get(tone_key, TONE_GUIDANCE["warm_mentor"])
        system_prompt = base_sys.replace("{tone_guidance}", tone_text)

        mode_file = THREAD_PROMPT_FILES.get(effective_mode)
        if mode_file:
            mode_text = _load_prompt_text(mode_file, home_dir=self._home_dir)
            if mode_text:
                system_prompt = f"{system_prompt}\n\n{mode_text}"

        transcript_lines = [
            f"{'User' if m.role == 'user' else 'Coach'}: {m.content}" for m in recent
        ]
        user_prompt = (
            f"=== LIVE USER CONTEXT ===\n{context_block}\n\n"
            f"=== CONVERSATION ({effective_mode}) ===\n" + "\n".join(transcript_lines)
        )

        brain_res = await self._brain.complete(
            BrainRequest(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                purpose=f"coach_{effective_mode}",
            )
        )
        parsed = parse_coach_output(brain_res.text)

        with self._db.session() as conn:
            executed = _execute_safe_daily_actions(conn, parsed, ref_today)
            created_proposal: coach_repo.CoachProposalRecord | None = None
            if parsed.proposal is not None:
                created_proposal = coach_repo.create_proposal(
                    conn,
                    kind=parsed.proposal.kind,
                    summary=parsed.proposal.summary,
                    payload=parsed.proposal.payload,
                )
            assistant_msg = coach_repo.add_message(
                conn,
                channel=channel,
                thread_kind="coach",
                role="assistant",
                content=parsed.reply,
                provider_used=brain_res.provider,
                model_used=brain_res.model,
                duration_ms=brain_res.duration_ms,
            )
            settings_repo.update_profile(
                conn,
                last_active_date=ref_today.isoformat(),
                cadence_state="normal",
                missed_pings_count=0,
            )

        return CoachTurnResult(
            user_message=user_msg,
            assistant_message=assistant_msg,
            executed=executed,
            proposal=created_proposal,
        )
