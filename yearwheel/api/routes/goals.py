"""Quarterly WOOP Themes and Milestones endpoints."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from yearwheel.services import goal_service
from yearwheel.storage.db import Database
from yearwheel.storage.repositories import goals as goals_repo

router = APIRouter(tags=["goals"])


class CreateGoalRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    quarter_label: str | None = None
    due_date: str | None = None
    obstacle: str = ""
    if_then_plan: str = ""
    area_ids: list[str] = Field(default_factory=list)
    milestones: list[str] = Field(default_factory=list)


class UpdateGoalWoopRequest(BaseModel):
    title: str | None = None
    obstacle: str | None = None
    if_then_plan: str | None = None


class ToggleMilestoneRequest(BaseModel):
    completed: bool


def _db(request: Request) -> Database:
    db: Database = request.app.state.db
    return db


@router.get("/api/goals")
def list_goals(request: Request, quarter: str | None = None) -> dict[str, object]:
    with _db(request).session() as conn:
        items = goal_service.list_quarter_goals(conn, quarter_label=quarter)
        return {"goals": [asdict(g) for g in items]}


@router.post("/api/goals", status_code=201)
def create_goal(payload: CreateGoalRequest, request: Request) -> dict[str, object]:
    try:
        with _db(request).session() as conn:
            created = goal_service.create_woop_goal(
                conn,
                title=payload.title,
                quarter_label=payload.quarter_label,
                due_date=payload.due_date,
                obstacle=payload.obstacle,
                if_then_plan=payload.if_then_plan,
                area_ids=payload.area_ids,
                milestones=payload.milestones,
            )
            return asdict(created)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.patch("/api/goals/{goal_id}")
def patch_goal_woop(
    goal_id: int, payload: UpdateGoalWoopRequest, request: Request
) -> dict[str, object]:
    with _db(request).session() as conn:
        updated = goals_repo.update_goal_woop(
            conn,
            goal_id=goal_id,
            title=payload.title,
            obstacle=payload.obstacle,
            if_then_plan=payload.if_then_plan,
        )
        if updated is None:
            raise HTTPException(status_code=404, detail="Goal not found.")
        return asdict(updated)


@router.patch("/api/milestones/{milestone_id}")
def patch_milestone(
    milestone_id: int, payload: ToggleMilestoneRequest, request: Request
) -> dict[str, object]:
    try:
        with _db(request).session() as conn:
            updated = goal_service.toggle_milestone(
                conn, milestone_id=milestone_id, completed=payload.completed
            )
            return asdict(updated)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
