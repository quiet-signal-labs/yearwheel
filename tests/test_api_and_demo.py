"""End-to-end API tests against the demo dataset."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_demo_wheel_goals_and_insights_endpoints(demo_client: TestClient) -> None:
    health = demo_client.get("/api/health")
    assert health.status_code == 200
    assert health.json()["demo_mode"] is True

    wheel = demo_client.get("/api/wheel")
    assert wheel.status_code == 200
    payload = wheel.json()
    assert payload["overview"]["max_possible_score"] == 110.0
    assert payload["overview"]["delta_total"] > 0
    assert len(payload["overview"]["spotlight_area_ids"]) == 3
    assert payload["insights"]["todays_lever"] is not None
    assert len(payload["insights"]["correlations"]) >= 1

    # Adjust a Wheel score live
    patched = demo_client.patch("/api/wheel/scores/health-fitness", json={"score": 8.5})
    assert patched.status_code == 200
    health_area = next(
        a for a in patched.json()["overview"]["areas"] if a["id"] == "health-fitness"
    )
    assert health_area["current_score"] == 8.5

    # Toggle a WOOP milestone
    goals = demo_client.get("/api/goals").json()["goals"]
    assert len(goals) == 3
    assert goals[0]["obstacle"]
    assert goals[0]["if_then_plan"]
    ms_id = goals[0]["milestones"][2]["id"]
    ms_res = demo_client.patch(f"/api/milestones/{ms_id}", json={"completed": True})
    assert ms_res.status_code == 200
    assert ms_res.json()["is_completed"] is True


def test_demo_planner_add_toggle_and_grace_pass(demo_client: TestClient) -> None:
    day = demo_client.get("/api/planner").json()
    assert day["has_seven_day_anchor"] is True
    assert day["grace_reserves"]["remaining"] == 2
    assert len(day["coming_up"]) == 3

    created = demo_client.post(
        "/api/planner/tasks",
        json={"title": "Buy running shoes", "section": "today"},
    )
    assert created.status_code == 201
    task_id = created.json()["id"]

    toggled = demo_client.patch(f"/api/planner/tasks/{task_id}", json={"completed": True})
    assert toggled.status_code == 200
    assert toggled.json()["is_completed"] is True

    grace = demo_client.post("/api/planner/grace-pass", json={"note": "Travel day"})
    assert grace.status_code == 200
    assert grace.json()["remaining"] == 1

    deleted = demo_client.delete(f"/api/planner/tasks/{task_id}")
    assert deleted.status_code == 200
