"""Loopback token authentication, Origin/Host guards, and agent scope separation.

Security Model:
- ``data/dashboard-token`` (0600): full local operator access (UI settings, secrets).
- ``data/agent-token`` (0600): scoped token used by ``yearwheel mcp``; strictly
  blocked from reading/writing secrets or changing settings.
- Browser signs in once via ``http://127.0.0.1:<port>/#token=<dashboard-token>``
  which exchanges the fragment token for an ``HttpOnly``, ``SameSite=Strict``
  cookie so tokens never linger in browser history or logs.
"""

from __future__ import annotations

import hmac
import os
import secrets
from pathlib import Path
from urllib.parse import urlparse

from fastapi import HTTPException, Request

from yearwheel.mcp.policy import is_agent_route_allowed

DASHBOARD_TOKEN_FILE = "dashboard-token"
AGENT_TOKEN_FILE = "agent-token"
SESSION_COOKIE_NAME = "yearwheel_session"

_ALLOWED_LOOPBACK_HOSTS = frozenset({"127.0.0.1", "localhost", "::1", "[::1]", "testserver"})


def load_or_create_token(path: Path) -> str:
    """Load an existing 256-bit hex token or create one with 0600 permissions."""
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        existing = path.read_text(encoding="utf-8").strip()
        if len(existing) >= 32:
            return existing
    token = secrets.token_hex(32)
    fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        os.write(fd, (token + "\n").encode("utf-8"))
    finally:
        os.close(fd)
    return token


def is_loopback_host(host_header: str) -> bool:
    """Verify the HTTP Host header targets loopback (blocks DNS rebinding)."""
    if not host_header:
        return True
    cleaned = host_header.strip().lower()
    host = cleaned.split("]")[0] + "]" if cleaned.startswith("[") else cleaned.split(":")[0]
    return host in _ALLOWED_LOOPBACK_HOSTS


def is_allowed_origin(origin_header: str | None) -> bool:
    """Verify browser Origin header (when present) is loopback."""
    if not origin_header:
        return True
    parsed = urlparse(origin_header)
    hostname = (parsed.hostname or "").lower()
    return hostname in {"127.0.0.1", "localhost", "::1"}


def extract_caller_scope(request: Request) -> str | None:
    """Return 'dashboard', 'agent', or None based on cookie / Bearer token."""
    dashboard_token: str | None = getattr(request.app.state, "dashboard_token", None)
    agent_token: str | None = getattr(request.app.state, "agent_token", None)

    presented: str | None = None
    auth_header = request.headers.get("authorization", "")
    if auth_header.lower().startswith("bearer "):
        presented = auth_header[7:].strip()
    elif cookie_val := request.cookies.get(SESSION_COOKIE_NAME):
        presented = cookie_val.strip()

    if not presented:
        return None
    if dashboard_token and hmac.compare_digest(presented, dashboard_token):
        return "dashboard"
    if agent_token and hmac.compare_digest(presented, agent_token):
        return "agent"
    return None


def require_dashboard_auth(request: Request) -> str:
    """FastAPI dependency enforcing dashboard-level authentication when enabled."""
    if not getattr(request.app.state, "require_auth", False):
        return "dashboard"
    scope = extract_caller_scope(request)
    if scope != "dashboard":
        raise HTTPException(
            status_code=401,
            detail="Dashboard authentication required. Open the private localhost link printed by 'yearwheel start'.",
        )
    return scope


def require_any_auth(request: Request) -> str:
    """FastAPI dependency allowing 'dashboard' callers or policy-allowed 'agent' callers."""
    if not getattr(request.app.state, "require_auth", False):
        return "dashboard"
    scope = extract_caller_scope(request)
    if scope is None:
        raise HTTPException(
            status_code=401,
            detail="Authentication required.",
        )
    if scope == "agent" and not is_agent_route_allowed(request.method, request.url.path):
        raise HTTPException(
            status_code=403,
            detail="This action requires dashboard access and is blocked for scoped MCP agents.",
        )
    return scope
