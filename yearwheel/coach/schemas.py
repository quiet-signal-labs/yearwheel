"""Pydantic v2 schemas and resilient JSON extraction for structured Coach outputs."""

from __future__ import annotations

import json
import re
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError, field_validator

_SECTION_ALIASES: dict[str, Literal["morning", "midday", "evening"]] = {
    "morning": "morning",
    "am": "morning",
    "midday": "midday",
    "mid-day": "midday",
    "mid_day": "midday",
    "afternoon": "midday",
    "noon": "midday",
    "evening": "evening",
    "night": "evening",
    "pm": "evening",
    "bedtime": "evening",
}

_CADENCE_ALIASES: dict[str, Literal["daily", "weekdays", "weekends", "weekly_target", "custom"]] = {
    "daily": "daily",
    "every_day": "daily",
    "everyday": "daily",
    "weekdays": "weekdays",
    "weekday": "weekdays",
    "weekends": "weekends",
    "weekend": "weekends",
    "weekly_target": "weekly_target",
    "weekly": "weekly_target",
    "custom": "custom",
}


def _normalize_routine_section(value: Any) -> Literal["morning", "midday", "evening"]:
    if isinstance(value, str):
        key = value.strip().lower().replace(" ", "_")
        if key in _SECTION_ALIASES:
            return _SECTION_ALIASES[key]
    return "morning"


def _normalize_cadence(
    value: Any,
) -> Literal["daily", "weekdays", "weekends", "weekly_target", "custom"]:
    if isinstance(value, str):
        key = value.strip().lower().replace(" ", "_").replace("-", "_")
        if key in _CADENCE_ALIASES:
            return _CADENCE_ALIASES[key]
        if "week" in key or "x" in key:
            return "weekly_target"
    return "daily"


def _normalize_weekly_target(value: Any) -> int | None:
    if value is None or value == "":
        return None
    try:
        n = int(value)
    except (TypeError, ValueError):
        return None
    if n < 1:
        return None
    return min(7, n)


class AddTaskAction(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    section: Literal["today", "morning", "midday", "evening"] = "today"
    area_id: str | None = None

    @field_validator("section", mode="before")
    @classmethod
    def _clean_task_section(cls, v: Any) -> str:
        if isinstance(v, str) and v.strip().lower() == "today":
            return "today"
        return _normalize_routine_section(v)


class DailyActions(BaseModel):
    complete_task_ids: list[int] = Field(default_factory=list)
    uncomplete_task_ids: list[int] = Field(default_factory=list)
    add_tasks: list[AddTaskAction] = Field(default_factory=list)
    apply_grace_pass: bool = False
    approve_proposal_ids: list[int] = Field(default_factory=list)
    dismiss_proposal_ids: list[int] = Field(default_factory=list)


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

    @field_validator("obstacle", "if_then_plan", mode="before")
    @classmethod
    def _none_to_empty(cls, v: Any) -> str:
        return "" if v is None else str(v)

    @field_validator("area_ids", mode="before")
    @classmethod
    def _clean_area_ids(cls, v: Any) -> list[str]:
        if v is None:
            return []
        if isinstance(v, str):
            return [v]
        if isinstance(v, list):
            return [str(x) for x in v if x is not None]
        return []

    @field_validator("milestones", mode="before")
    @classmethod
    def _clean_milestones(cls, v: Any) -> list[str]:
        if v is None:
            return []
        if isinstance(v, list):
            out: list[str] = []
            for item in v:
                if isinstance(item, str) and item.strip():
                    out.append(item.strip())
                elif isinstance(item, dict) and isinstance(item.get("title"), str):
                    out.append(item["title"].strip())
            return out
        return []


class OnboardingRoutineItem(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    section: Literal["morning", "midday", "evening"] = "morning"
    cadence: Literal["daily", "weekdays", "weekends", "weekly_target", "custom"] = "daily"
    weekly_target: int | None = Field(default=None, ge=1, le=7)
    area_id: str | None = None

    @field_validator("section", mode="before")
    @classmethod
    def _clean_section(cls, v: Any) -> str:
        return _normalize_routine_section(v)

    @field_validator("cadence", mode="before")
    @classmethod
    def _clean_cadence(cls, v: Any) -> str:
        return _normalize_cadence(v)

    @field_validator("weekly_target", mode="before")
    @classmethod
    def _clean_target(cls, v: Any) -> int | None:
        return _normalize_weekly_target(v)


class OnboardingPlanPayload(BaseModel):
    scores: dict[str, float] = Field(default_factory=dict)
    visions: dict[str, str] = Field(default_factory=dict)
    spotlights: list[str] = Field(default_factory=list)
    goals: list[OnboardingGoalItem] = Field(default_factory=list)
    routines: list[OnboardingRoutineItem] = Field(default_factory=list)

    @field_validator("scores", mode="before")
    @classmethod
    def _clean_scores(cls, v: Any) -> dict[str, float]:
        if not isinstance(v, dict):
            return {}
        cleaned: dict[str, float] = {}
        for k, raw in v.items():
            if raw is None:
                continue
            try:
                num = float(raw)
            except (TypeError, ValueError):
                continue
            cleaned[str(k)] = max(0.0, min(10.0, round(num * 2) / 2))
        return cleaned

    @field_validator("visions", mode="before")
    @classmethod
    def _clean_visions(cls, v: Any) -> dict[str, str]:
        if not isinstance(v, dict):
            return {}
        return {
            str(k): str(val).strip() for k, val in v.items() if val is not None and str(val).strip()
        }

    @field_validator("spotlights", mode="before")
    @classmethod
    def _clean_spotlights(cls, v: Any) -> list[str]:
        if not isinstance(v, list):
            return []
        return [str(x) for x in v if x is not None]

    @field_validator("goals", mode="before")
    @classmethod
    def _clean_goals(cls, v: Any) -> list[Any]:
        if not isinstance(v, list):
            return []
        normalized: list[Any] = []
        for item in v:
            if isinstance(item, dict) and "area_id" in item and "area_ids" not in item:
                copy = dict(item)
                copy["area_ids"] = [copy.pop("area_id")] if copy.get("area_id") else []
                normalized.append(copy)
            else:
                normalized.append(item)
        return normalized

    @field_validator("routines", mode="before")
    @classmethod
    def _clean_routines(cls, v: Any) -> list[Any]:
        return v if isinstance(v, list) else []


class ScoreUpdatePayload(BaseModel):
    scores: dict[str, float]
    reflection_note: str = ""
    is_official_monthly: bool = True

    @field_validator("scores", mode="before")
    @classmethod
    def _clean_scores(cls, v: Any) -> dict[str, float]:
        if not isinstance(v, dict):
            return {}
        cleaned: dict[str, float] = {}
        for k, raw in v.items():
            if raw is None:
                continue
            try:
                num = float(raw)
            except (TypeError, ValueError):
                continue
            cleaned[str(k)] = max(0.0, min(10.0, round(num * 2) / 2))
        return cleaned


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

    @field_validator("section", mode="before")
    @classmethod
    def _clean_section(cls, v: Any) -> str:
        return _normalize_routine_section(v)

    @field_validator("cadence", mode="before")
    @classmethod
    def _clean_cadence(cls, v: Any) -> str:
        return _normalize_cadence(v)

    @field_validator("weekly_target", mode="before")
    @classmethod
    def _clean_target(cls, v: Any) -> int | None:
        return _normalize_weekly_target(v)


_FENCED_JSON_RE = re.compile(r"```(?:json)?\s*(\{.*\})\s*```", re.DOTALL | re.IGNORECASE)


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
