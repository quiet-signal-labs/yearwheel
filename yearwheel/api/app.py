"""FastAPI application factory serving the loopback JSON API, SPA, and background loops."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from yearwheel import __version__
from yearwheel.api.routes import coach, goals, health, planner, settings, wheel
from yearwheel.auth import (
    AGENT_TOKEN_FILE,
    DASHBOARD_TOKEN_FILE,
    is_allowed_origin,
    is_loopback_host,
    load_or_create_token,
    require_any_auth,
)
from yearwheel.brain.router import BrainRouter
from yearwheel.coach.engine import CoachEngine
from yearwheel.home import PACKAGE_ROOT
from yearwheel.instance import clear_instance, write_instance
from yearwheel.secrets import SecretStore
from yearwheel.services.scheduler_service import CheckinScheduler
from yearwheel.storage.db import Database
from yearwheel.storage.migrations import run_migrations
from yearwheel.telegram.bot import TelegramBotBridge
from yearwheel.telegram.pairing import PairingManager

WEB_DIST_DIR = PACKAGE_ROOT / "web" / "dist"


def create_app(
    db: Database,
    *,
    demo_mode: bool = False,
    require_auth: bool = False,
    enable_background_tasks: bool = False,
    bind_host: str | None = None,
    bind_port: int | None = None,
    secret_store: SecretStore | None = None,
    brain_router: BrainRouter | None = None,
) -> FastAPI:
    """Create a configured Yearwheel FastAPI application bound to ``db``."""
    run_migrations(db)

    data_dir = db.path.parent
    dashboard_token = load_or_create_token(data_dir / DASHBOARD_TOKEN_FILE)
    agent_token = load_or_create_token(data_dir / AGENT_TOKEN_FILE)
    secrets = secret_store if secret_store is not None else SecretStore()
    brain = brain_router if brain_router is not None else BrainRouter(db, secrets)
    coach_engine = CoachEngine(db, brain, home_dir=data_dir.parent)
    pairing = PairingManager()
    telegram_bridge = TelegramBotBridge(db, secrets, coach_engine, pairing)
    scheduler = CheckinScheduler(db, telegram_bridge)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        tasks: list[asyncio.Task[None]] = []
        inst_id: str | None = None
        if bind_host and bind_port:
            info = write_instance(data_dir, host=bind_host, port=bind_port)
            inst_id = info.instance_id
            _app.state.instance_id = inst_id
        if enable_background_tasks:
            tasks.append(asyncio.create_task(telegram_bridge.run_forever(), name="telegram-poll"))
            tasks.append(asyncio.create_task(scheduler.run_forever(), name="checkin-scheduler"))
        try:
            yield
        finally:
            if inst_id:
                clear_instance(data_dir, instance_id=inst_id)
            telegram_bridge.stop()
            scheduler.stop()
            for task in tasks:
                task.cancel()
            if tasks:
                await asyncio.gather(*tasks, return_exceptions=True)

    app = FastAPI(
        title="Yearwheel",
        version=__version__,
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.db = db
    app.state.demo_mode = demo_mode
    app.state.require_auth = require_auth
    app.state.dashboard_token = dashboard_token
    app.state.agent_token = agent_token
    app.state.secrets = secrets
    app.state.brain = brain
    app.state.coach = coach_engine
    app.state.pairing = pairing
    app.state.telegram = telegram_bridge
    app.state.scheduler = scheduler

    @app.middleware("http")
    async def loopback_origin_guard(
        request: Request,
        call_next: Callable[[Request], Awaitable[Response]],
    ) -> Response:
        if not is_loopback_host(request.headers.get("host", "")):
            return JSONResponse({"detail": "Non-loopback Host header rejected."}, status_code=403)
        if not is_allowed_origin(request.headers.get("origin")):
            return JSONResponse({"detail": "Cross-origin request rejected."}, status_code=403)
        return await call_next(request)

    app.include_router(health.router)
    app.include_router(wheel.router, dependencies=[Depends(require_any_auth)])
    app.include_router(goals.router, dependencies=[Depends(require_any_auth)])
    app.include_router(planner.router, dependencies=[Depends(require_any_auth)])
    app.include_router(coach.router)
    app.include_router(settings.router)

    if WEB_DIST_DIR.is_dir():
        assets_dir = WEB_DIST_DIR / "assets"
        if assets_dir.is_dir():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

        index_html = WEB_DIST_DIR / "index.html"

        @app.get("/{full_path:path}", include_in_schema=False, response_model=None)
        def serve_spa(full_path: str) -> FileResponse | JSONResponse:
            if full_path.startswith("api/"):
                return JSONResponse({"detail": "Not found"}, status_code=404)
            candidate: Path = (WEB_DIST_DIR / full_path).resolve()
            if full_path and candidate.is_file() and WEB_DIST_DIR.resolve() in candidate.parents:
                return FileResponse(candidate)
            return FileResponse(index_html)

    return app
