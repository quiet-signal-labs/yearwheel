"""Pydantic v2 schemas and resilient JSON extraction for structured Coach outputs."""

from __future__ import annotations

import json
import re
from typing import Literal

from pydantic import BaseModel, Field, ValidationError


class AddTaskAction(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    section: Literal["today", "morning", "midday", "evening"] = "today"
    area_id: str | None = None


class DailyActions(BaseModel):
    complete_task_ids: list[int] = Field(default_factory=list)
    uncomplete_task_ids: list[int] = Field(default_factory=list)
    add_tasks: list[AddTaskAction] = Field(default_factory=list)
    apply_grace_pass: bool = False


class ProposalDraft(BaseModel):
    kind: Literal["onboarding_plan", "score_update", "goal_update", "routine_update"]
    summary: str = Field(..., min_length=1, max_length=300)
    payload: dict[str, object] = Field(default_factory=dict)


class CoachTurnOutput(BaseModel):
    reply: str = Field(..., min_length=1)
    actions: DailyActions = Field(default_factory=DailyActions)
    proposal: ProposalDraft | None = None


class OnboardingGoalItem(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    area_ids: list[str] = Field(default_factory=list)
    obstacle: str = ""
    if_then_plan: str = ""
    milestones: list[str] = Field(default_factory=list)


class OnboardingRoutineItem(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    section: Literal["morning", "midday", "evening"] = "morning"
    cadence: Literal["daily", "weekdays", "weekends", "weekly_target", "custom"] = "daily"
    weekly_target: int | None = Field(default=None, ge=1, le=7)
    area_id: str | None = None


class OnboardingPlanPayload(BaseModel):
    scores: dict[str, float] = Field(default_factory=dict)
    visions: dict[str, str] = Field(default_factory=dict)
    spotlights: list[str] = Field(default_factory=list)
    goals: list[OnboardingGoalItem] = Field(default_factory=list)
    routines: list[OnboardingRoutineItem] = Field(default_factory=list)


class ScoreUpdatePayload(BaseModel):
    scores: dict[str, float]
    reflection_note: str = ""
    is_official_monthly: bool = True


class GoalUpdatePayload(BaseModel):
    goal_id: int | None = None
    title: str | None = None
    obstacle: str | None = None
    if_then_plan: str | None = None
    area_ids: list[str] = Field(default_factory=list)
    milestones: list[str] = Field(default_factory=list)


class RoutineUpdatePayload(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    section: Literal["morning", "midday", "evening"] = "morning"
    cadence: Literal["daily", "weekdays", "weekends", "weekly_target", "custom"] = "daily"
    weekly_target: int | None = Field(default=None, ge=1, le=7)
    area_id: str | None = None


_FENCED_JSON_RE = re.compile(r"```(?:json)?\s*(\{.*?\})\s*```", re.DOTALL | re.IGNORECASE)


def parse_coach_output(raw_text: str) -> CoachTurnOutput:
    """Parse structured Coach JSON, falling back cleanly to plain prose if unfenced."""
    cleaned = raw_text.strip()
    if not cleaned:
        return CoachTurnOutput(reply="I'm here—tell me what's on your mind today.")

    candidates: list[str] = []
    match = _FENCED_JSON_RE.search(cleaned)
    if match:
        candidates.append(match.group(1))
    if cleaned.startswith("{") and cleaned.endswith("}"):
        candidates.append(cleaned)
    else:
        first_brace = cleaned.find("{")
        last_brace = cleaned.rfind("}")
        if first_brace != -1 and last_brace > first_brace:
            candidates.append(cleaned[first_brace : last_brace + 1])

    for candidate in candidates:
        try:
            data = json.loads(candidate)
            if isinstance(data, dict) and isinstance(data.get("reply"), str):
                return CoachTurnOutput.model_validate(data)
        except (ValueError, ValidationError):
            continue

    return CoachTurnOutput(reply=cleaned)
