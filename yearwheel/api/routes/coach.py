"""FastAPI endpoints for Coach chat, WOOP Onboarding, Proposals, and Weekly Buddy Card."""

from __future__ import annotations

from dataclasses import asdict
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field

from yearwheel.auth import require_any_auth, require_dashboard_auth
from yearwheel.brain.base import BrainError
from yearwheel.coach.engine import CoachEngine
from yearwheel.services import buddy_card_service, proposal_service, wheel_service
from yearwheel.storage.db import Database
from yearwheel.storage.repositories import coach as coach_repo
from yearwheel.storage.repositories import settings as settings_repo

router = APIRouter(tags=["coach"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    thread_kind: Literal["coach", "general", "onboarding", "daily", "weekly", "monthly"] = "coach"


class CreateProposalRequest(BaseModel):
    kind: Literal["onboarding_plan", "score_update", "goal_update", "routine_update"]
    summary: str = Field(..., min_length=1, max_length=300)
    payload: dict[str, object] = Field(default_factory=dict)


def _db(request: Request) -> Database:
    db: Database = request.app.state.db
    return db


def _coach(request: Request) -> CoachEngine:
    engine: CoachEngine = request.app.state.coach
    return engine


@router.get("/api/coach/state", dependencies=[Depends(require_any_auth)])
def get_coach_state(request: Request) -> dict[str, object]:
    with _db(request).session() as conn:
        profile = settings_repo.get_profile(conn)
        messages = coach_repo.list_messages(conn, limit=60)
        pending = coach_repo.list_proposals(conn, status="pending", limit=10)
        recent_resolved = [
            p for p in coach_repo.list_proposals(conn, limit=12) if p.status != "pending"
        ][:5]
        buddy_card = buddy_card_service.build_weekly_buddy_card(conn)
        wheel_overview = wheel_service.get_wheel_overview(conn)

    return {
        "onboarding_status": profile.onboarding_status,
        "coach_tone": profile.coach_tone,
        "brain_provider": profile.brain_provider,
        "messages": [asdict(m) for m in messages],
        "pending_proposals": [asdict(p) for p in pending],
        "recent_proposals": [asdict(p) for p in recent_resolved],
        "buddy_card": asdict(buddy_card),
        "areas": [asdict(a) for a in wheel_overview.areas],
    }


@router.post("/api/coach/chat", dependencies=[Depends(require_dashboard_auth)])
async def send_chat(payload: ChatRequest, request: Request) -> dict[str, object]:
    try:
        turn = await _coach(request).handle_message(
            user_text=payload.message,
            channel="web",
            thread_kind=payload.thread_kind,
        )
    except BrainError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return {
        "user_message": asdict(turn.user_message),
        "assistant_message": asdict(turn.assistant_message),
        "executed": asdict(turn.executed),
        "proposal": asdict(turn.proposal) if turn.proposal else None,
    }


@router.post("/api/coach/proposals", status_code=201, dependencies=[Depends(require_any_auth)])
def create_proposal_route(payload: CreateProposalRequest, request: Request) -> dict[str, object]:
    """Allow scoped MCP agents (or dashboard) to draft a pending proposal for user approval."""
    with _db(request).session() as conn:
        created = coach_repo.create_proposal(
            conn,
            kind=payload.kind,
            summary=payload.summary,
            payload=payload.payload,
        )
        return {"proposal": asdict(created)}


@router.post(
    "/api/coach/proposals/{proposal_id}/apply", dependencies=[Depends(require_dashboard_auth)]
)
def apply_proposal_route(proposal_id: int, request: Request) -> dict[str, object]:
    try:
        with _db(request).session() as conn:
            resolved = proposal_service.apply_proposal(conn, proposal_id)
            return {"proposal": asdict(resolved)}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post(
    "/api/coach/proposals/{proposal_id}/dismiss", dependencies=[Depends(require_dashboard_auth)]
)
def dismiss_proposal_route(proposal_id: int, request: Request) -> dict[str, object]:
    try:
        with _db(request).session() as conn:
            resolved = proposal_service.dismiss_proposal(conn, proposal_id)
            return {"proposal": asdict(resolved)}
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/api/coach/buddy-card", dependencies=[Depends(require_any_auth)])
def get_buddy_card(request: Request) -> dict[str, object]:
    with _db(request).session() as conn:
        card = buddy_card_service.build_weekly_buddy_card(conn)
        return asdict(card)
