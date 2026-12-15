"""Tests for OS Keychain SecretStore, redaction, loopback Origin/Host guards, and token scopes."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from yearwheel.api.app import create_app
from yearwheel.auth import is_allowed_origin, is_loopback_host
from yearwheel.secrets import MemorySecretBackend, SecretStore, masked_hint
from yearwheel.storage.db import Database


def test_secret_store_redacts_and_falls_back_to_env() -> None:
    backend = MemorySecretBackend()
    store = SecretStore(backend=backend, env={"OPENAI_API_KEY": "sk-env-12345678"})

    env_status = store.status_for("openai_api_key")
    assert env_status["configured"] is True
    assert env_status["source"] == "env"
    assert env_status["hint"] == "…5678"
    assert "sk-env-12345678" not in str(env_status)

    # Keychain takes precedence over env
    store.set("openai_api_key", "sk-keychain-9999")
    kc_status = store.status_for("openai_api_key")
    assert kc_status["source"] == "keychain"
    assert kc_status["hint"] == "…9999"
    assert store.get("openai_api_key") == "sk-keychain-9999"

    store.delete("openai_api_key")
    assert store.get("openai_api_key") == "sk-env-12345678"
    assert masked_hint("ab") == "••••"


def test_loopback_guards_reject_external_hosts_and_origins() -> None:
    assert is_loopback_host("127.0.0.1:7420") is True
    assert is_loopback_host("localhost:7420") is True
    assert is_loopback_host("[::1]:7420") is True
    assert is_loopback_host("evil.example.com") is False

    assert is_allowed_origin("http://127.0.0.1:5173") is True
    assert is_allowed_origin("http://localhost:7420") is True
    assert is_allowed_origin("https://evil.example.com") is False


def test_auth_scopes_block_agent_token_from_settings_and_secrets(tmp_path: Path) -> None:
    db = Database(tmp_path / "secure.db")
    store = SecretStore(backend=MemorySecretBackend(), env={})
    app = create_app(db, demo_mode=False, require_auth=True, secret_store=store)
    client = TestClient(app)

    dash_token: str = app.state.dashboard_token
    agent_token: str = app.state.agent_token
    assert dash_token != agent_token

    # Unauthenticated blocked
    assert client.get("/api/wheel").status_code == 401
    assert client.get("/api/settings").status_code == 401

    # Scoped agent-token can read wheel, CANNOT touch settings or secrets!
    assert (
        client.get("/api/wheel", headers={"Authorization": f"Bearer {agent_token}"}).status_code
        == 200
    )
    assert (
        client.get("/api/settings", headers={"Authorization": f"Bearer {agent_token}"}).status_code
        == 401
    )
    assert (
        client.put(
            "/api/settings/secrets/telegram_bot_token",
            headers={"Authorization": f"Bearer {agent_token}"},
            json={"value": "12345:secret"},
        ).status_code
        == 401
    )

    # Dashboard token exchanges for HttpOnly cookie and accesses settings + writes secret safely
    login = client.post("/api/auth/session", json={"token": dash_token})
    assert login.status_code == 200
    saved = client.put(
        "/api/settings/secrets/telegram_bot_token", json={"value": "12345:ABCDEF8x2f"}
    )
    assert saved.status_code == 200
    body_text = saved.text
    assert "12345:ABCDEF8x2f" not in body_text
    assert saved.json()["secret"]["hint"] == "…8x2f"

    # Cross-origin blocked with 403
    bad_origin = client.get("/api/health", headers={"Origin": "https://evil.example.com"})
    assert bad_origin.status_code == 403
