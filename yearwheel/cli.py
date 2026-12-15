"""Yearwheel CLI entrypoint (`yearwheel start`, `yearwheel demo`, `yearwheel doctor`)."""

from __future__ import annotations

import shutil
import sys
import tempfile
import webbrowser
from pathlib import Path

import typer
import uvicorn

from yearwheel import __version__, service_manager
from yearwheel.api.app import WEB_DIST_DIR, create_app
from yearwheel.config import DEFAULT_HOST, DEFAULT_PORT
from yearwheel.home import db_path_for, resolve_home
from yearwheel.mcp import connect as mcp_connect
from yearwheel.mcp.server import run_stdio_server
from yearwheel.services.demo_service import seed_demo_data
from yearwheel.services.export_service import export_full_json
from yearwheel.storage.db import Database
from yearwheel.storage.migrations import run_migrations

app = typer.Typer(
    name="yearwheel",
    help="Local-first, evidence-backed 1-Year Life Fulfillment & AI Coaching app.",
    no_args_is_help=True,
)
service_app = typer.Typer(
    name="service",
    help="Run Yearwheel silently in the background at login (macOS launchd / Linux systemd).",
    no_args_is_help=True,
)
app.add_typer(service_app, name="service")


@app.command()
def start(
    host: str = typer.Option(DEFAULT_HOST, help="Bind host (defaults to loopback 127.0.0.1)."),
    port: int = typer.Option(DEFAULT_PORT, help="Port to serve the local dashboard on."),
    home: Path | None = typer.Option(None, help="Override YEARWHEEL_HOME directory."),
    open_browser: bool = typer.Option(True, "--open/--no-open", help="Open browser automatically."),
) -> None:
    """Launch the local Yearwheel dashboard and API with loopback token auth."""
    resolved_home = resolve_home(home)
    db = Database(db_path_for(resolved_home))
    fastapi_app = create_app(
        db,
        demo_mode=False,
        require_auth=True,
        enable_background_tasks=True,
        bind_host=host,
        bind_port=port,
    )
    token: str = fastapi_app.state.dashboard_token
    private_url = f"http://{host}:{port}/#token={token}"

    typer.echo(f"Yearwheel v{__version__} running locally.")
    typer.echo(f"Open your private dashboard: {private_url}")
    typer.echo(f"Database: {db.path}")
    if open_browser:
        webbrowser.open(private_url)

    uvicorn.run(fastapi_app, host=host, port=port, log_level="warning")


@app.command()
def demo(
    host: str = typer.Option(DEFAULT_HOST, help="Bind host (defaults to loopback 127.0.0.1)."),
    port: int = typer.Option(DEFAULT_PORT, help="Port to serve the demo dashboard on."),
    open_browser: bool = typer.Option(True, "--open/--no-open", help="Open browser automatically."),
) -> None:
    """Boot an isolated temporary SQLite demo with a fictional 6-month journey."""
    tmp_dir = Path(tempfile.mkdtemp(prefix="yearwheel-demo-"))
    try:
        db = Database(tmp_dir / "yearwheel-demo.db")
        run_migrations(db)
        with db.session() as conn:
            seed_demo_data(conn)
        fastapi_app = create_app(db, demo_mode=True)
        url = f"http://{host}:{port}"
        typer.echo(f"Yearwheel Demo Mode v{__version__} -> {url}")
        typer.echo(
            "Using a temporary fictional 6-month SQLite database (nothing saved to your real profile)."
        )
        if open_browser:
            webbrowser.open(url)
        uvicorn.run(fastapi_app, host=host, port=port, log_level="warning")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)


@app.command()
def doctor(
    home: Path | None = typer.Option(None, help="Override YEARWHEEL_HOME directory."),
) -> None:
    """Check local environment, database health, frontend bundle, and subscription CLIs."""
    resolved_home = resolve_home(home)
    db = Database(db_path_for(resolved_home))
    run_migrations(db)

    typer.echo(f"Yearwheel v{__version__}")
    typer.echo(f"Python:   {sys.version.split()[0]}")
    typer.echo(f"Home:     {resolved_home}")
    typer.echo(f"Database: {db.path} (OK)")
    typer.echo(
        f"Web UI:   {'built' if (WEB_DIST_DIR / 'index.html').is_file() else 'not built (run npm run build in frontend/)'}"
    )
    for cli_name in ("claude", "codex", "gemini"):
        found = shutil.which(cli_name)
        typer.echo(f"CLI {cli_name:6}: {found or 'not found on PATH'}")


@app.command()
def mcp(
    home: Path | None = typer.Option(None, help="Override YEARWHEEL_HOME directory."),
) -> None:
    """Run the Yearwheel local MCP server over stdio (used by Claude, Codex, Antigravity)."""
    resolved_home = resolve_home(home)
    run_stdio_server(data_dir=resolved_home / "data")


@app.command()
def connect(
    client: str | None = typer.Argument(
        None,
        help="Optional client id: claude-desktop, claude-code, codex, or antigravity. Defaults to all detected.",
    ),
    remove: bool = typer.Option(False, "--remove", help="Remove Yearwheel from agent MCP configs."),
) -> None:
    """Connect (or remove) Yearwheel's local MCP server in your installed AI agent apps."""
    statuses = mcp_connect.list_client_statuses()
    targets = (
        [s for s in statuses if s.id == client] if client else [s for s in statuses if s.detected]
    )
    if not targets:
        typer.echo("No matching AI agent installations found.")
        return

    for item in targets:
        if remove:
            updated = mcp_connect.disconnect_client(item.id)
            typer.echo(f"Removed Yearwheel from {updated.label} ({updated.config_path})")
        else:
            updated = mcp_connect.connect_client(item.id)
            typer.echo(f"✓ Connected Yearwheel to {updated.label} ({updated.config_path})")


@app.command()
def export(
    output: Path | None = typer.Option(None, "-o", "--output", help="Write JSON backup to a file."),
    home: Path | None = typer.Option(None, help="Override YEARWHEEL_HOME directory."),
) -> None:
    """Export all non-secret Yearwheel data as portable JSON."""
    resolved_home = resolve_home(home)
    db = Database(db_path_for(resolved_home))
    run_migrations(db)
    with db.session() as conn:
        blob = export_full_json(conn)
    if output:
        output.write_text(blob, encoding="utf-8")
        typer.echo(f"Exported Yearwheel backup to {output}")
    else:
        typer.echo(blob)


@service_app.command("install")
def service_install(
    host: str = typer.Option(DEFAULT_HOST, help="Bind host (defaults to loopback 127.0.0.1)."),
    port: int = typer.Option(DEFAULT_PORT, help="Port to serve the local dashboard on."),
    home: Path | None = typer.Option(None, help="Override YEARWHEEL_HOME directory."),
    open_browser: bool = typer.Option(
        True, "--open/--no-open", help="Open your private dashboard in the browser."
    ),
) -> None:
    """Install and start Yearwheel as a background service (no open terminal needed)."""
    try:
        status = service_manager.install_service(home=home, host=host, port=port)
    except RuntimeError as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc

    typer.echo(f"✓ Yearwheel background service installed ({status.platform}).")
    typer.echo(f"Status:    {status.detail}")
    typer.echo(f"Dashboard: {status.private_url}")
    if status.service_path:
        typer.echo(f"Service:   {status.service_path}")
    typer.echo(f"Logs:      {status.log_path}")
    if open_browser:
        webbrowser.open(status.private_url)


@service_app.command("status")
def service_status(
    host: str = typer.Option(DEFAULT_HOST, help="Bind host."),
    port: int = typer.Option(DEFAULT_PORT, help="Port."),
    home: Path | None = typer.Option(None, help="Override YEARWHEEL_HOME directory."),
) -> None:
    """Show whether Yearwheel is running in the background and print its URL + log path."""
    status = service_manager.get_service_status(home=home, host=host, port=port)
    typer.echo(f"Platform:  {status.platform}")
    typer.echo(f"Installed: {'yes' if status.installed else 'no'}")
    typer.echo(f"Running:   {'yes' if status.running else 'no'}")
    if status.pid is not None:
        typer.echo(f"PID:       {status.pid}")
    typer.echo(f"Status:    {status.detail}")
    typer.echo(f"Dashboard: {status.private_url}")
    if status.service_path:
        typer.echo(f"Service:   {status.service_path}")
    typer.echo(f"Logs:      {status.log_path}")


@service_app.command("restart")
def service_restart(
    host: str = typer.Option(DEFAULT_HOST, help="Bind host."),
    port: int = typer.Option(DEFAULT_PORT, help="Port."),
    home: Path | None = typer.Option(None, help="Override YEARWHEEL_HOME directory."),
) -> None:
    """Restart the installed Yearwheel background service."""
    try:
        status = service_manager.restart_service(home=home, host=host, port=port)
    except RuntimeError as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    typer.echo(f"✓ Restarted Yearwheel service. {status.detail}")
    typer.echo(f"Dashboard: {status.private_url}")


@service_app.command("open")
def service_open(
    host: str = typer.Option(DEFAULT_HOST, help="Bind host."),
    port: int = typer.Option(DEFAULT_PORT, help="Port."),
    home: Path | None = typer.Option(None, help="Override YEARWHEEL_HOME directory."),
) -> None:
    """Open the private authenticated Yearwheel dashboard URL in your browser."""
    status = service_manager.get_service_status(home=home, host=host, port=port)
    typer.echo(f"Opening {status.private_url}")
    webbrowser.open(status.private_url)


@service_app.command("uninstall")
def service_uninstall(
    home: Path | None = typer.Option(None, help="Override YEARWHEEL_HOME directory."),
) -> None:
    """Stop and remove the Yearwheel OS background service."""
    try:
        service_manager.uninstall_service(home=home)
    except RuntimeError as exc:
        typer.secho(f"Error: {exc}", fg=typer.colors.RED, err=True)
        raise typer.Exit(code=1) from exc
    typer.echo("✓ Yearwheel background service stopped and removed.")


def main() -> None:
    app()


if __name__ == "__main__":
    main()
