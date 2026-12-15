"""Daily Planner, Routines, Grace Passes, and Fresh Start endpoints."""

from __future__ import annotations

from dataclasses import asdict
from datetime import date
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from yearwheel.config import local_today
from yearwheel.services import planner_service
from yearwheel.storage.db import Database
from yearwheel.storage.repositories import planner as planner_repo
from yearwheel.storage.repositories import settings as settings_repo

router = APIRouter(tags=["planner"])


class CreateTaskRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=240)
    task_date: str | None = None
    section: Literal["today", "morning", "midday", "evening"] = "today"
    area_id: str | None = None
    goal_id: int | None = None


class ToggleTaskRequest(BaseModel):
    completed: bool


class CreateRoutineRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    section: Literal["morning", "midday", "evening"] = "morning"
    cadence: Literal["daily", "weekdays", "weekends", "weekly_target", "custom"] = "daily"
    weekly_target: int | None = Field(default=None, ge=1, le=7)
    days_of_week: list[int] | None = None
    area_id: str | None = None
    goal_id: int | None = None


class ApplyGracePassRequest(BaseModel):
    applied_date: str | None = None
    routine_id: int | None = None
    note: str = ""


def _db(request: Request) -> Database:
    db: Database = request.app.state.db
    return db


def _parse_iso_date(raw: str | None) -> date | None:
    if not raw:
        return None
    try:
        return date.fromisoformat(raw)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"Invalid ISO date: {raw!r}") from exc


@router.get("/api/planner")
def get_planner(request: Request, date_str: str | None = None) -> dict[str, object]:
    selected = _parse_iso_date(date_str)
    with _db(request).session() as conn:
        view = planner_service.get_planner_day(conn, selected_date=selected)
        return asdict(view)


@router.post("/api/planner/tasks", status_code=201)
def add_task(payload: CreateTaskRequest, request: Request) -> dict[str, object]:
    with _db(request).session() as conn:
        profile = settings_repo.get_profile(conn)
        ref_today = local_today(profile.timezone)
        target_date = _parse_iso_date(payload.task_date) or ref_today
        created = planner_repo.create_task(
            conn,
            task_date=target_date.isoformat(),
            section=payload.section,
            title=payload.title,
            area_id=payload.area_id,
            goal_id=payload.goal_id,
        )
        settings_repo.update_profile(conn, last_active_date=ref_today.isoformat())
        return asdict(created)


@router.patch("/api/planner/tasks/{task_id}")
def toggle_task(task_id: int, payload: ToggleTaskRequest, request: Request) -> dict[str, object]:
    with _db(request).session() as conn:
        updated = planner_repo.toggle_task(conn, task_id, payload.completed)
        if updated is None:
            raise HTTPException(status_code=404, detail="Task not found.")
        profile = settings_repo.get_profile(conn)
        settings_repo.update_profile(
            conn, last_active_date=local_today(profile.timezone).isoformat()
        )
        return asdict(updated)


@router.delete("/api/planner/tasks/{task_id}")
def remove_task(task_id: int, request: Request) -> dict[str, object]:
    with _db(request).session() as conn:
        deleted = planner_repo.delete_task(conn, task_id)
        if not deleted:
            raise HTTPException(status_code=404, detail="Task not found.")
        return {"deleted": True, "id": task_id}


@router.post("/api/planner/routines", status_code=201)
def add_routine(payload: CreateRoutineRequest, request: Request) -> dict[str, object]:
    with _db(request).session() as conn:
        routine = planner_repo.create_routine(
            conn,
            title=payload.title,
            section=payload.section,
            cadence=payload.cadence,
            weekly_target=payload.weekly_target,
            days_of_week=payload.days_of_week,
            area_id=payload.area_id,
            goal_id=payload.goal_id,
        )
        profile = settings_repo.get_profile(conn)
        planner_service.materialize_routines_for_date(conn, local_today(profile.timezone))
        return asdict(routine)


@router.post("/api/planner/grace-pass")
def spend_grace_pass(payload: ApplyGracePassRequest, request: Request) -> dict[str, object]:
    target = _parse_iso_date(payload.applied_date)
    try:
        with _db(request).session() as conn:
            status = planner_service.apply_grace_pass(
                conn,
                applied_date=target,
                routine_id=payload.routine_id,
                note=payload.note,
            )
            return asdict(status)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/api/planner/fresh-start/ack")
def ack_fresh_start(request: Request) -> dict[str, object]:
    with _db(request).session() as conn:
        planner_service.acknowledge_fresh_start(conn)
        return {"acknowledged": True}
