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
