"""Tests for CoachEngine, structured JSON parsing, atomic proposals, and privacy-safe Buddy Card."""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from yearwheel.api.app import create_app
from yearwheel.brain.base import BrainRequest, BrainResult, ProviderStatus
from yearwheel.brain.router import BrainRouter
from yearwheel.coach.engine import CoachEngine
from yearwheel.coach.schemas import parse_coach_output
from yearwheel.secrets import MemorySecretBackend, SecretStore
from yearwheel.services import buddy_card_service, goal_service, proposal_service, wheel_service
from yearwheel.storage.db import Database
from yearwheel.storage.migrations import run_migrations
from yearwheel.storage.repositories import areas as areas_repo
from yearwheel.storage.repositories import coach as coach_repo
from yearwheel.storage.repositories import planner as planner_repo
from yearwheel.storage.repositories import settings as settings_repo


class _ScriptedBrain:
    id = "scripted"
    label = "Scripted Test Brain"
    kind = "subscription_cli"

    def __init__(self, responses: list[str]) -> None:
        self._responses = list(responses)

    def health_check(self) -> ProviderStatus:
        return ProviderStatus(self.id, self.label, self.kind, True, "OK")

    async def complete(self, req: BrainRequest) -> BrainResult:
        text = self._responses.pop(0)
        return BrainResult(text=text, provider=self.id, model="scripted-1", duration_ms=15)


def test_parse_coach_output_handles_fenced_json_and_plain_prose() -> None:
    fenced = (
        'Sure!\n```json\n{"reply": "Logged your walk.", "actions": {"complete_task_ids": [4]}}\n```'
    )
    parsed = parse_coach_output(fenced)
    assert parsed.reply == "Logged your walk."
    assert parsed.actions.complete_task_ids == [4]
    assert parsed.proposal is None

    plain = parse_coach_output("Just a calm reflection with no JSON block.")
    assert plain.reply == "Just a calm reflection with no JSON block."
    assert plain.actions.complete_task_ids == []


@pytest.mark.asyncio
async def test_coach_checks_off_today_task_and_creates_onboarding_proposal(db: Database) -> None:
    today = date(2027, 3, 10)
    with db.session() as conn:
        settings_repo.update_profile(conn, brain_provider="scripted")
        task = planner_repo.create_task(
            conn, task_date=today.isoformat(), section="morning", title="30 min morning walk"
        )

    onboarding_json = json.dumps(
        {
            "reply": "Checked off your morning walk and drafted your 1-year plan below.",
            "actions": {
                "complete_task_ids": [task.id],
                "add_tasks": [{"title": "Stretch 5 min", "section": "evening"}],
            },
            "proposal": {
                "kind": "onboarding_plan",
                "summary": "Save initial 11-area baseline, 3 Spotlights, and Q1 WOOP plan",
                "payload": {
                    "scores": {"health-fitness": 6.5, "career": 8.0},
                    "visions": {"health-fitness": "Train 4x/week consistently."},
                    "spotlights": ["health-fitness", "love-romance", "contribution-purpose"],
                    "goals": [
                        {
                            "title": "1. Keep small promises",
                            "area_ids": ["health-fitness"],
                            "obstacle": "Late afternoon fatigue.",
                            "if_then_plan": "If 5pm hits, walk 15 min right away.",
                            "milestones": ["Hit 4x/week for 8 weeks"],
                        }
                    ],
                    "routines": [
                        {
                            "title": "15 min walk",
                            "section": "morning",
                            "cadence": "daily",
                            "area_id": "health-fitness",
                        }
                    ],
                },
            },
        }
    )

    store = SecretStore(backend=MemorySecretBackend(), env={})
    router = BrainRouter(
        db, store, providers={"scripted": _ScriptedBrain([f"```json\n{onboarding_json}\n```"])}
    )
    engine = CoachEngine(db, router)

    turn = await engine.handle_message(
        user_text="I did my morning walk, ready to finalize onboarding.",
        thread_kind="onboarding",
        today=today,
    )
    assert turn.executed.completed_tasks == ["30 min morning walk"]
    assert turn.executed.added_tasks == ["Stretch 5 min"]
    assert turn.proposal is not None
    assert turn.proposal.status == "pending"

    # Nothing in Goals/Vision changed until explicit Apply!
    with db.session() as conn:
        assert goal_service.list_quarter_goals(conn, today=today) == []
        applied = proposal_service.apply_proposal(conn, turn.proposal.id, today=today)
        assert applied.status == "applied"

        overview = wheel_service.get_wheel_overview(conn, today=today)
        assert len(overview.spotlight_area_ids) == 3
        health = next(a for a in overview.areas if a.id == "health-fitness")
        assert health.current_score == 6.5
        assert health.vision == "Train 4x/week consistently."

        goals = goal_service.list_quarter_goals(conn, today=today)
        assert len(goals) == 1
        assert goals[0].obstacle == "Late afternoon fatigue."
        assert settings_repo.get_profile(conn).onboarding_status == "completed"


@pytest.mark.asyncio
async def test_coach_supports_verbal_proposal_acceptance(db: Database) -> None:
    today = date(2027, 3, 15)
    with db.session() as conn:
        settings_repo.update_profile(conn, brain_provider="scripted")

    draft_turn = json.dumps(
        {
            "reply": "Here is your plan — click Apply below or just reply 'apply'.",
            "actions": {},
            "proposal": {
                "kind": "onboarding_plan",
                "summary": "Save initial 11-area onboarding plan",
                "payload": {
                    "scores": {"health-fitness": 4.0, "self-worth": 4.0},
                    "visions": {"health-fitness": "Move 4x a week."},
                    "spotlights": ["health-fitness", "self-worth"],
                    "goals": [
                        {
                            "title": "Move consistently",
                            "area_ids": ["health-fitness"],
                            "obstacle": "Tired after work.",
                            "if_then_plan": "If tired at 5pm, walk 10 min.",
                            "milestones": ["Walk 3x this week"],
                        }
                    ],
                    "routines": [],
                },
            },
        }
    )
    approve_turn = json.dumps(
        {
            "reply": "Saved! Your Wheel of Life and Q1 goals are live.",
            "actions": {"approve_proposal_ids": [1]},
            "proposal": None,
        }
    )

    store = SecretStore(backend=MemorySecretBackend(), env={})
    router = BrainRouter(
        db,
        store,
        providers={
            "scripted": _ScriptedBrain(
                [f"```json\n{draft_turn}\n```", f"```json\n{approve_turn}\n```"]
            )
        },
    )
    engine = CoachEngine(db, router)

    first = await engine.handle_message(user_text="Those fit!", today=today)
    assert first.proposal is not None
    assert first.proposal.status == "pending"

    second = await engine.handle_message(user_text="Looks great, apply it.", today=today)
    assert second.executed.applied_proposals == ["Save initial 11-area onboarding plan"]
    with db.session() as conn:
        assert settings_repo.get_profile(conn).onboarding_status == "completed"
        assert len(goal_service.list_quarter_goals(conn, today=today)) == 1


def test_apply_proposal_tolerates_common_llm_payload_quirks(db: Database) -> None:
    """Real LLMs occasionally emit cadence='weekly', display names, null fields, or 0 targets."""
    today = date(2027, 4, 1)
    with db.session() as conn:
        prop = coach_repo.create_proposal(
            conn,
            kind="onboarding_plan",
            summary="Onboarding with realistic LLM formatting variations",
            payload={
                "scores": {"Health & Fitness": "3", "love_romance": 0, "career": 7.5},
                "visions": {"Health & Fitness": "Train 3x a week", "career": None},
                "spotlights": ["Health & Fitness", "Love & Romance"],
                "goals": [
                    {
                        "title": "1. Get back to the gym",
                        "area_id": "Health & Fitness",
                        "obstacle": None,
                        "if_then_plan": "If tired, walk 10 min.",
                        "milestones": [{"title": "Go 3x in week 1"}],
                    }
                ],
                "routines": [
                    {
                        "title": "Gym session",
                        "section": "afternoon",
                        "cadence": "weekly",
                        "weekly_target": 0,
                        "area_id": "Health & Fitness",
                    },
                    {
                        "title": "One small dating step",
                        "section": "night",
                        "cadence": "3x_week",
                        "weekly_target": 3,
                        "area_id": "Love & Romance",
                    },
                ],
            },
        )
        resolved = proposal_service.apply_proposal(conn, prop.id, today=today)
        assert resolved.status == "applied"
        overview = wheel_service.get_wheel_overview(conn, today=today)
        assert "health-fitness" in overview.spotlight_area_ids
        assert "love-romance" in overview.spotlight_area_ids
        love = next(a for a in overview.areas if a.id == "love-romance")
        assert love.current_score == 0.0
        routines = planner_repo.list_routines(conn)
        assert len(routines) == 2
        assert routines[0].section == "midday"
        assert routines[0].cadence == "weekly_target"
        assert routines[1].section == "evening"


def test_buddy_card_never_leaks_private_vision_or_task_titles(db: Database) -> None:
    today = date(2027, 5, 10)
    with db.session() as conn:
        areas_repo.upsert_vision(
            conn,
            area_id="love-romance",
            challenge_year=2027,
            statement="SECRET PRIVATE JOURNAL VISION TEXT DO NOT SHARE",
        )
        planner_repo.create_task(
            conn,
            task_date=today.isoformat(),
            section="today",
            title="PRIVATE THERAPY APPOINTMENT NOTE",
        )
        wheel_service.set_quarter_spotlights(conn, area_ids=["love-romance"], today=today)
        card = buddy_card_service.build_weekly_buddy_card(conn, today=today)

    assert "SECRET PRIVATE JOURNAL" not in card.share_text
    assert "PRIVATE THERAPY" not in card.share_text
    assert "Love & Romance" in card.share_text


def test_coach_api_state_and_buddy_card_endpoints(tmp_path: Path) -> None:
    db = Database(tmp_path / "coach-api.db")
    run_migrations(db)
    store = SecretStore(backend=MemorySecretBackend(), env={})
    app = create_app(db, demo_mode=True, require_auth=False, secret_store=store)
    client = TestClient(app)

    state_res = client.get("/api/coach/state?thread_kind=general")
    assert state_res.status_code == 200
    assert "buddy_card" in state_res.json()

    buddy_res = client.get("/api/coach/buddy-card")
    assert buddy_res.status_code == 200
    assert "Wheel Score:" in buddy_res.json()["share_text"]
