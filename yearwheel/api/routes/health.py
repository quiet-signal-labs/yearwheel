"""Health and runtime diagnostics endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Request

from yearwheel import __version__

router = APIRouter(tags=["health"])


@router.get("/api/health")
def health(request: Request) -> dict[str, object]:
    return {
        "status": "ok",
        "version": __version__,
        "demo_mode": bool(getattr(request.app.state, "demo_mode", False)),
    }


@router.get("/api/instance")
def instance_info(request: Request) -> dict[str, object]:
    """Unauthenticated loopback identity endpoint verified by ``yearwheel mcp``."""
    return {
        "app": "yearwheel",
        "version": __version__,
        "instance_id": getattr(request.app.state, "instance_id", ""),
    }
