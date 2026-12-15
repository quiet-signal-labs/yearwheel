"""One-command MCP auto-connector for Claude Desktop, Claude Code, Codex, and Antigravity.

Security Invariant:
Only the local ``yearwheel`` command path and ``["mcp"]`` arguments are written
into an agent's MCP config—NEVER any API key, Telegram token, or dashboard token.
Every modified config file is backed up to ``<file>.yearwheel.bak`` first.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

MCP_SERVER_KEY = "yearwheel"


@dataclass(frozen=True)
class AgentClientStatus:
    id: str
    label: str
    config_path: str
    detected: bool
    connected: bool


def _yearwheel_command() -> tuple[str, list[str]]:
    """Return the exact command + args to launch ``yearwheel mcp`` reliably."""
    venv_bin = Path(sys.executable).resolve().parent / (
        "yearwheel.exe" if sys.platform == "win32" else "yearwheel"
    )
    if venv_bin.is_file():
        return str(venv_bin), ["mcp"]
    found = shutil.which("yearwheel")
    if found:
        return found, ["mcp"]
    return str(Path(sys.executable).resolve()), ["-m", "yearwheel", "mcp"]


def _client_config_paths(home: Path | None = None) -> dict[str, tuple[str, Path, str]]:
    """Map client_id -> (human label, config file path, format 'json'|'toml')."""
    user_home = home if home is not None else Path.home()

    if sys.platform == "darwin":
        claude_desktop = (
            user_home / "Library" / "Application Support" / "Claude" / "claude_desktop_config.json"
        )
    elif sys.platform == "win32":
        appdata = Path(os.environ.get("APPDATA") or str(user_home / "AppData" / "Roaming"))
        claude_desktop = appdata / "Claude" / "claude_desktop_config.json"
    else:
        claude_desktop = user_home / ".config" / "Claude" / "claude_desktop_config.json"

    return {
        "claude-desktop": ("Claude Desktop", claude_desktop, "json"),
        "claude-code": ("Claude Code", user_home / ".claude.json", "json"),
        "antigravity": (
            "Antigravity",
            user_home / ".gemini" / "antigravity" / "mcp_config.json",
            "json",
        ),
        "codex": ("Codex", user_home / ".codex" / "config.toml", "toml"),
    }


def _is_json_connected(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        servers = data.get("mcpServers") if isinstance(data, dict) else None
        return isinstance(servers, dict) and MCP_SERVER_KEY in servers
    except (OSError, ValueError):
        return False


def _is_toml_connected(path: Path) -> bool:
    if not path.is_file():
        return False
    try:
        text = path.read_text(encoding="utf-8")
        return bool(re.search(r"(?m)^\[mcp_servers\.yearwheel\]\s*$", text))
    except OSError:
        return False


def list_client_statuses(*, home: Path | None = None) -> list[AgentClientStatus]:
    statuses: list[AgentClientStatus] = []
    for cid, (label, path, fmt) in _client_config_paths(home=home).items():
        detected = path.is_file() or path.parent.is_dir()
        connected = _is_json_connected(path) if fmt == "json" else _is_toml_connected(path)
        statuses.append(
            AgentClientStatus(
                id=cid,
                label=label,
                config_path=str(path),
                detected=detected,
                connected=connected,
            )
        )
    return statuses


def _backup_if_exists(path: Path) -> None:
    if path.is_file():
        backup = path.with_name(path.name + ".yearwheel.bak")
        shutil.copy2(path, backup)


def connect_client(client_id: str, *, home: Path | None = None) -> AgentClientStatus:
    clients = _client_config_paths(home=home)
    if client_id not in clients:
        raise ValueError(f"Unknown agent client: {client_id!r}")
    label, path, fmt = clients[client_id]
    command, args = _yearwheel_command()

    path.parent.mkdir(parents=True, exist_ok=True)
    _backup_if_exists(path)

    if fmt == "json":
        data: dict[str, object] = {}
        if path.is_file():
            try:
                loaded = json.loads(path.read_text(encoding="utf-8"))
                if isinstance(loaded, dict):
                    data = loaded
            except ValueError as exc:
                raise ValueError(
                    f"{path} is not valid JSON; please check it before connecting."
                ) from exc
        servers = data.get("mcpServers")
        if not isinstance(servers, dict):
            servers = {}
            data["mcpServers"] = servers
        servers[MCP_SERVER_KEY] = {"command": command, "args": args}
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    else:
        existing = path.read_text(encoding="utf-8") if path.is_file() else ""
        cleaned = _strip_toml_yearwheel_section(existing).rstrip()
        block = (
            f"\n\n[mcp_servers.{MCP_SERVER_KEY}]\n"
            f"command = {json.dumps(command)}\n"
            f"args = {json.dumps(args)}\n"
        )
        new_text = (cleaned + block).lstrip("\n")
        path.write_text(new_text, encoding="utf-8")

    return AgentClientStatus(
        id=client_id,
        label=label,
        config_path=str(path),
        detected=True,
        connected=True,
    )


def _strip_toml_yearwheel_section(text: str) -> str:
    return re.sub(
        r"(?ms)^\[mcp_servers\.yearwheel\]\s*\n.*?(?=^\[|\Z)",
        "",
        text,
    )


def disconnect_client(client_id: str, *, home: Path | None = None) -> AgentClientStatus:
    clients = _client_config_paths(home=home)
    if client_id not in clients:
        raise ValueError(f"Unknown agent client: {client_id!r}")
    label, path, fmt = clients[client_id]

    if path.is_file():
        _backup_if_exists(path)
        if fmt == "json":
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except ValueError:
                data = {}
            if isinstance(data, dict) and isinstance(data.get("mcpServers"), dict):
                data["mcpServers"].pop(MCP_SERVER_KEY, None)
                path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        else:
            existing = path.read_text(encoding="utf-8")
            updated = _strip_toml_yearwheel_section(existing).strip()
            path.write_text((updated + "\n") if updated else "", encoding="utf-8")

    return AgentClientStatus(
        id=client_id,
        label=label,
        config_path=str(path),
        detected=path.is_file() or path.parent.is_dir(),
        connected=False,
    )
