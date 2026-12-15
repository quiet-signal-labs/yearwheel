"""Wheel of Life, Vision, Quarterly Spotlights, and Insights endpoints."""

from __future__ import annotations

from dataclasses import asdict
from typing import Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from yearwheel.config import local_today
from yearwheel.services import insights_service, wheel_service
from yearwheel.storage.db import Database
from yearwheel.storage.repositories import areas as areas_repo
from yearwheel.storage.repositories import settings as settings_repo

router = APIRouter(tags=["wheel"])


class ScoreUpdateRequest(BaseModel):
    score: float = Field(..., ge=0.0, le=10.0)
    kind: Literal["manual", "pulse", "monthly"] = "manual"


class SpotlightsUpdateRequest(BaseModel):
    area_ids: list[str]
    quarter_label: str | None = None


class VisionUpdateRequest(BaseModel):
    statement: str = Field(..., min_length=1, max_length=1000)


def _db(request: Request) -> Database:
    db: Database = request.app.state.db
    return db


@router.get("/api/wheel")
def get_wheel(request: Request) -> dict[str, object]:
    with _db(request).session() as conn:
        overview = wheel_service.get_wheel_overview(conn)
        insights = insights_service.compute_insights(conn)
        return {
            "overview": asdict(overview),
            "insights": asdict(insights),
        }


@router.patch("/api/wheel/scores/{area_id}")
def patch_area_score(
    area_id: str, payload: ScoreUpdateRequest, request: Request
) -> dict[str, object]:
    try:
        with _db(request).session() as conn:
            overview = wheel_service.update_area_score(
                conn, area_id=area_id, score=payload.score, kind=payload.kind
            )
            insights = insights_service.compute_insights(conn)
            return {
                "overview": asdict(overview),
                "insights": asdict(insights),
            }
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.put("/api/wheel/spotlights")
def put_spotlights(payload: SpotlightsUpdateRequest, request: Request) -> dict[str, object]:
    try:
        with _db(request).session() as conn:
            wheel_service.set_quarter_spotlights(
                conn,
                area_ids=payload.area_ids,
                quarter_label=payload.quarter_label,
            )
            overview = wheel_service.get_wheel_overview(conn)
            insights = insights_service.compute_insights(conn)
            return {
                "overview": asdict(overview),
                "insights": asdict(insights),
            }
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.put("/api/vision/{area_id}")
def put_vision(area_id: str, payload: VisionUpdateRequest, request: Request) -> dict[str, object]:
    with _db(request).session() as conn:
        valid_ids = {a.id for a in areas_repo.list_life_areas(conn)}
        if area_id not in valid_ids:
            raise HTTPException(status_code=404, detail=f"Unknown life area: {area_id}")
        profile = settings_repo.get_profile(conn)
        year = local_today(profile.timezone).year
        entry = areas_repo.upsert_vision(
            conn,
            area_id=area_id,
            challenge_year=year,
            statement=payload.statement,
        )
        return asdict(entry)
