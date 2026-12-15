"""Tests for local MCP server policy, CoreClient verification, connect/disconnect, and export."""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

from yearwheel.api.app import create_app
from yearwheel.instance import write_instance
from yearwheel.mcp import connect as mcp_connect
from yearwheel.mcp.client import CoreClient, CoreUnavailableError
from yearwheel.mcp.policy import is_agent_route_allowed
from yearwheel.mcp.server import build_mcp_server
from yearwheel.secrets import MemorySecretBackend, SecretStore
from yearwheel.services.demo_service import seed_demo_data
from yearwheel.services.export_service import export_full_json
from yearwheel.storage.db import Database
from yearwheel.storage.migrations import run_migrations


def test_agent_policy_blocks_destructive_and_secret_routes() -> None:
    assert is_agent_route_allowed("GET", "/api/wheel") is True
    assert is_agent_route_allowed("GET", "/api/planner") is True
    assert is_agent_route_allowed("POST", "/api/planner/tasks") is True
    assert is_agent_route_allowed("PATCH", "/api/planner/tasks/42") is True
    assert is_agent_route_allowed("POST", "/api/coach/proposals") is True

    # Explicitly forbidden for scoped agent-token callers
    assert is_agent_route_allowed("DELETE", "/api/planner/tasks/42") is False
    assert is_agent_route_allowed("PATCH", "/api/wheel/scores/health-fitness") is False
    assert is_agent_route_allowed("GET", "/api/settings") is False
    assert is_agent_route_allowed("PUT", "/api/settings/secrets/telegram_bot_token") is False
    assert is_agent_route_allowed("POST", "/api/coach/proposals/1/apply") is False


def test_scoped_agent_token_enforced_by_fastapi(tmp_path: Path) -> None:
    db = Database(tmp_path / "mcp-sec.db")
    store = SecretStore(backend=MemorySecretBackend(), env={})
    app = create_app(db, require_auth=True, secret_store=store)
    client = TestClient(app)
    agent_headers = {"Authorization": f"Bearer {app.state.agent_token}"}

    # Allowed: read wheel + add task + create pending proposal
    assert client.get("/api/wheel", headers=agent_headers).status_code == 200
    created = client.post(
        "/api/planner/tasks",
        headers=agent_headers,
        json={"title": "Agent-added walk", "section": "today"},
    )
    assert created.status_code == 201
    tid = created.json()["id"]

    prop = client.post(
        "/api/coach/proposals",
        headers=agent_headers,
        json={"kind": "goal_update", "summary": "Draft goal", "payload": {"title": "Test"}},
    )
    assert prop.status_code == 201

    # Blocked (403 policy wall or 401 dashboard-only): delete task, mutate score directly, touch settings
    assert client.delete(f"/api/planner/tasks/{tid}", headers=agent_headers).status_code == 403
    assert (
        client.patch(
            "/api/wheel/scores/health-fitness",
            headers=agent_headers,
            json={"score": 9.0},
        ).status_code
        == 403
    )
    assert client.get("/api/settings", headers=agent_headers).status_code == 401


@pytest.mark.asyncio
async def test_core_client_verifies_instance_and_mcp_server_builds(tmp_path: Path) -> None:
    db = Database(tmp_path / "data" / "yearwheel.db")
    run_migrations(db)
    with db.session() as conn:
        seed_demo_data(conn)
    store = SecretStore(backend=MemorySecretBackend(), env={})
    app = create_app(db, require_auth=True, secret_store=store)
    data_dir = db.path.parent

    # Without instance.json, CoreClient fails closed cleanly
    core = CoreClient(data_dir, transport=httpx.ASGITransport(app=app))
    with pytest.raises(CoreUnavailableError):
        await core.request("GET", "/api/wheel")

    # Write matching instance.json -> verified connection succeeds!
    info = write_instance(data_dir, host="127.0.0.1", port=7420)
    app.state.instance_id = info.instance_id

    wheel = await core.request("GET", "/api/wheel")
    assert "overview" in wheel

    # MCPServer constructs cleanly with all 8 tools registered
    server = build_mcp_server(data_dir=data_dir, client=core)
    assert server.name == "yearwheel"


def test_mcp_connect_and_disconnect_json_and_toml_without_secrets(tmp_path: Path) -> None:
    # Seed pre-existing Claude Code JSON & Codex TOML files to verify non-destructive merge
    claude_cfg = tmp_path / ".claude.json"
    claude_cfg.write_text(
        json.dumps({"mcpServers": {"other": {"command": "echo"}}}), encoding="utf-8"
    )

    codex_dir = tmp_path / ".codex"
    codex_dir.mkdir()
    codex_cfg = codex_dir / "config.toml"
    codex_cfg.write_text('model = "gpt-5"\n', encoding="utf-8")

    st_claude = mcp_connect.connect_client("claude-code", home=tmp_path)
    assert st_claude.connected is True
    assert (tmp_path / ".claude.json.yearwheel.bak").is_file()
    merged_json = json.loads(claude_cfg.read_text(encoding="utf-8"))
    assert "other" in merged_json["mcpServers"]
    assert merged_json["mcpServers"]["yearwheel"]["args"][-1] == "mcp"
    assert "token" not in claude_cfg.read_text(encoding="utf-8").lower()

    st_codex = mcp_connect.connect_client("codex", home=tmp_path)
    assert st_codex.connected is True
    toml_text = codex_cfg.read_text(encoding="utf-8")
    assert 'model = "gpt-5"' in toml_text
    assert "[mcp_servers.yearwheel]" in toml_text

    # Clean disconnect restores files without touching pre-existing config
    mcp_connect.disconnect_client("claude-code", home=tmp_path)
    after_json = json.loads(claude_cfg.read_text(encoding="utf-8"))
    assert "yearwheel" not in after_json["mcpServers"]
    assert "other" in after_json["mcpServers"]

    mcp_connect.disconnect_client("codex", home=tmp_path)
    after_toml = codex_cfg.read_text(encoding="utf-8")
    assert "[mcp_servers.yearwheel]" not in after_toml
    assert 'model = "gpt-5"' in after_toml


def test_export_full_json_contains_data_and_no_secrets(db: Database) -> None:
    with db.session() as conn:
        seed_demo_data(conn)
        raw = export_full_json(conn)
    parsed = json.loads(raw)
    assert parsed["wheel_overview"]["max_possible_score"] == 110.0
    assert len(parsed["snapshots"]) == 6
    assert "api_key" not in raw.lower()
