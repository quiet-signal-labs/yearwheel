"""Explicit server-side policy for scoped ``agent-token`` (MCP) callers.

Security Invariant:
External AI apps (Claude Desktop, Claude Code, Codex, Antigravity) connect via
``yearwheel mcp`` using ``data/agent-token`` — NEVER ``data/dashboard-token``.
They may read life progress, log safe daily task updates, and submit confirmable
Proposals, but are strictly forbidden from reading/writing OS Keychain secrets,
modifying settings, or deleting tasks/data.
"""

from __future__ import annotations

import re

# Explicit (METHOD, regex path) allowlist for scoped agent callers.
AGENT_ALLOWED_ROUTES: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("GET", re.compile(r"^/api/health$")),
    ("GET", re.compile(r"^/api/instance$")),
    ("GET", re.compile(r"^/api/wheel$")),
    ("GET", re.compile(r"^/api/goals$")),
    ("GET", re.compile(r"^/api/planner$")),
    ("GET", re.compile(r"^/api/coach/buddy-card$")),
    ("POST", re.compile(r"^/api/planner/tasks$")),
    ("PATCH", re.compile(r"^/api/planner/tasks/\d+$")),
    ("POST", re.compile(r"^/api/coach/proposals$")),
)


def is_agent_route_allowed(method: str, path: str) -> bool:
    """Return True iff ``(method, path)`` is permitted for an ``agent-token`` caller."""
    upper = method.upper()
    clean_path = path.rstrip("/") or "/"
    return any(m == upper and pattern.match(clean_path) for m, pattern in AGENT_ALLOWED_ROUTES)
