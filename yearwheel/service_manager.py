"""Cross-platform OS background service manager (macOS launchd & Linux systemd --user).

Allows Yearwheel to run silently at login without keeping a terminal window open,
preserving the user's CLI PATH so subscription agents (claude, codex, gemini) and
local voice synthesis remain accessible from the background service.
"""

from __future__ import annotations

import os
import plistlib
import re
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

from yearwheel.auth import load_or_create_token
from yearwheel.config import DEFAULT_HOST, DEFAULT_PORT
from yearwheel.home import resolve_home

LAUNCHD_LABEL = "com.quietsignallabs.yearwheel"
SYSTEMD_UNIT_NAME = "yearwheel.service"

_EXTRA_PATH_DIRS = (
    "/opt/homebrew/bin",
    "/opt/homebrew/sbin",
    "/usr/local/bin",
    "~/.local/bin",
    "~/.npm-global/bin",
    "/usr/bin",
    "/bin",
    "/usr/sbin",
    "/sbin",
)


@dataclass(frozen=True)
class ServiceStatus:
    platform: str
    installed: bool
    running: bool
    pid: int | None
    service_path: Path | None
    log_path: Path
    url: str
    private_url: str
    detail: str


def build_service_path_env(current_path: str | None = None) -> str:
    """Build a deduplicated PATH preserving Homebrew & user CLI bins under launchd/systemd."""
    raw = current_path if current_path is not None else os.environ.get("PATH", "")
    seen: list[str] = []
    for entry in [*raw.split(os.pathsep), *_EXTRA_PATH_DIRS]:
        expanded = str(Path(entry).expanduser()) if entry.startswith("~") else entry.strip()
        if expanded and expanded not in seen:
            seen.append(expanded)
    return os.pathsep.join(seen)


def launchd_plist_path() -> Path:
    return Path.home() / "Library" / "LaunchAgents" / f"{LAUNCHD_LABEL}.plist"


def systemd_unit_path() -> Path:
    xdg_cfg = os.environ.get("XDG_CONFIG_HOME")
    base = Path(xdg_cfg) if xdg_cfg else Path.home() / ".config"
    return base / "systemd" / "user" / SYSTEMD_UNIT_NAME


def log_file_path(home_dir: Path) -> Path:
    log_dir = home_dir / "data" / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir / "yearwheel.log"


def render_launchd_plist(
    *,
    home_dir: Path,
    python_executable: str | None = None,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    path_env: str | None = None,
) -> bytes:
    """Render an Apple LaunchAgent property list (XML bytes) for Yearwheel."""
    py_exe = python_executable or sys.executable
    log_path = str(log_file_path(home_dir))
    payload = {
        "Label": LAUNCHD_LABEL,
        "ProgramArguments": [
            py_exe,
            "-m",
            "yearwheel",
            "start",
            "--host",
            host,
            "--port",
            str(port),
            "--no-open",
        ],
        "WorkingDirectory": str(home_dir),
        "EnvironmentVariables": {
            "PATH": path_env or build_service_path_env(),
            "YEARWHEEL_HOME": str(home_dir),
        },
        "RunAtLoad": True,
        "KeepAlive": True,
        "StandardOutPath": log_path,
        "StandardErrorPath": log_path,
    }
    return plistlib.dumps(payload, fmt=plistlib.FMT_XML, sort_keys=True)


def render_systemd_unit(
    *,
    home_dir: Path,
    python_executable: str | None = None,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    path_env: str | None = None,
) -> str:
    """Render a Linux ``systemd --user`` service unit for Yearwheel."""
    py_exe = python_executable or sys.executable
    env_path = path_env or build_service_path_env()
    log_path = log_file_path(home_dir)
    return (
        "[Unit]\n"
        "Description=Yearwheel Local Life Fulfillment Dashboard\n"
        "After=network.target\n\n"
        "[Service]\n"
        "Type=simple\n"
        f"WorkingDirectory={home_dir}\n"
        f'Environment="PATH={env_path}"\n'
        f'Environment="YEARWHEEL_HOME={home_dir}"\n'
        f"ExecStart={py_exe} -m yearwheel start --host {host} --port {port} --no-open\n"
        "Restart=on-failure\n"
        "RestartSec=3\n"
        f"StandardOutput=append:{log_path}\n"
        f"StandardError=append:{log_path}\n\n"
        "[Install]\n"
        "WantedBy=default.target\n"
    )


def _run_cmd(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


def _gui_domain() -> str:
    return f"gui/{os.getuid()}"


def _parse_launchd_pid(output: str) -> int | None:
    match = re.search(r"\bpid\s*=\s*(\d+)", output)
    return int(match.group(1)) if match else None


def _private_dashboard_url(home_dir: Path, host: str, port: int) -> tuple[str, str]:
    base_url = f"http://{host}:{port}"
    token = load_or_create_token(home_dir / "data" / "dashboard-token")
    return base_url, f"{base_url}/#token={token}"


def get_service_status(
    *,
    home: Path | None = None,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
) -> ServiceStatus:
    """Inspect whether Yearwheel's OS background service is installed and running."""
    home_dir = resolve_home(home)
    log_path = log_file_path(home_dir)
    base_url, private_url = _private_dashboard_url(home_dir, host, port)

    if sys.platform == "darwin":
        plist_path = launchd_plist_path()
        installed = plist_path.is_file()
        if not installed:
            return ServiceStatus(
                platform="macos-launchd",
                installed=False,
                running=False,
                pid=None,
                service_path=plist_path,
                log_path=log_path,
                url=base_url,
                private_url=private_url,
                detail="Not installed. Run `yearwheel service install` to run in the background.",
            )
        proc = _run_cmd(["launchctl", "print", f"{_gui_domain()}/{LAUNCHD_LABEL}"])
        pid = _parse_launchd_pid(proc.stdout) if proc.returncode == 0 else None
        running = proc.returncode == 0 and pid is not None
        detail = (
            f"Running in background (PID {pid})."
            if running
            else "Installed, but currently stopped. Run `yearwheel service restart`."
        )
        return ServiceStatus(
            platform="macos-launchd",
            installed=True,
            running=running,
            pid=pid,
            service_path=plist_path,
            log_path=log_path,
            url=base_url,
            private_url=private_url,
            detail=detail,
        )

    if sys.platform.startswith("linux"):
        unit_path = systemd_unit_path()
        installed = unit_path.is_file()
        if not installed:
            return ServiceStatus(
                platform="linux-systemd",
                installed=False,
                running=False,
                pid=None,
                service_path=unit_path,
                log_path=log_path,
                url=base_url,
                private_url=private_url,
                detail="Not installed. Run `yearwheel service install` to run in the background.",
            )
        active = _run_cmd(["systemctl", "--user", "is-active", SYSTEMD_UNIT_NAME])
        running = active.returncode == 0 and active.stdout.strip() == "active"
        pid_proc = _run_cmd(
            ["systemctl", "--user", "show", "-p", "MainPID", "--value", SYSTEMD_UNIT_NAME]
        )
        pid_raw = pid_proc.stdout.strip()
        pid = int(pid_raw) if pid_raw.isdigit() and int(pid_raw) > 0 else None
        return ServiceStatus(
            platform="linux-systemd",
            installed=True,
            running=running,
            pid=pid,
            service_path=unit_path,
            log_path=log_path,
            url=base_url,
            private_url=private_url,
            detail=(
                f"Running in background (PID {pid})." if running else "Installed, not running."
            ),
        )

    return ServiceStatus(
        platform=sys.platform,
        installed=False,
        running=False,
        pid=None,
        service_path=None,
        log_path=log_path,
        url=base_url,
        private_url=private_url,
        detail="Background service auto-install supports macOS and Linux. On Windows, run `yearwheel start` via Task Scheduler.",
    )


def install_service(
    *,
    home: Path | None = None,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
) -> ServiceStatus:
    """Install and start Yearwheel as a login-scoped OS background service."""
    home_dir = resolve_home(home)

    if sys.platform == "darwin":
        plist_path = launchd_plist_path()
        plist_path.parent.mkdir(parents=True, exist_ok=True)
        plist_bytes = render_launchd_plist(home_dir=home_dir, host=host, port=port)
        plist_path.write_bytes(plist_bytes)

        domain = _gui_domain()
        # Cleanly boot out any previous registration first so reinstall is idempotent.
        _run_cmd(["launchctl", "bootout", f"{domain}/{LAUNCHD_LABEL}"])
        res = _run_cmd(["launchctl", "bootstrap", domain, str(plist_path)])
        if res.returncode != 0:
            err = (res.stderr or res.stdout).strip()
            raise RuntimeError(f"launchctl bootstrap failed: {err}")
        _run_cmd(["launchctl", "kickstart", "-k", f"{domain}/{LAUNCHD_LABEL}"])
        time.sleep(0.4)
        return get_service_status(home=home_dir, host=host, port=port)

    if sys.platform.startswith("linux"):
        unit_path = systemd_unit_path()
        unit_path.parent.mkdir(parents=True, exist_ok=True)
        unit_path.write_text(
            render_systemd_unit(home_dir=home_dir, host=host, port=port), encoding="utf-8"
        )
        _run_cmd(["systemctl", "--user", "daemon-reload"])
        res = _run_cmd(["systemctl", "--user", "enable", "--now", SYSTEMD_UNIT_NAME])
        if res.returncode != 0:
            err = (res.stderr or res.stdout).strip()
            raise RuntimeError(f"systemctl enable failed: {err}")
        time.sleep(0.4)
        return get_service_status(home=home_dir, host=host, port=port)

    raise RuntimeError(
        "Automatic background service install supports macOS (launchd) and Linux (systemd). "
        "On Windows, add `yearwheel start --no-open` to Task Scheduler."
    )


def restart_service(
    *,
    home: Path | None = None,
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
) -> ServiceStatus:
    """Restart an already-installed Yearwheel background service."""
    home_dir = resolve_home(home)

    if sys.platform == "darwin":
        plist_path = launchd_plist_path()
        if not plist_path.is_file():
            return install_service(home=home_dir, host=host, port=port)
        domain = _gui_domain()
        res = _run_cmd(["launchctl", "kickstart", "-k", f"{domain}/{LAUNCHD_LABEL}"])
        if res.returncode != 0:
            _run_cmd(["launchctl", "bootstrap", domain, str(plist_path)])
            _run_cmd(["launchctl", "kickstart", "-k", f"{domain}/{LAUNCHD_LABEL}"])
        time.sleep(0.4)
        return get_service_status(home=home_dir, host=host, port=port)

    if sys.platform.startswith("linux"):
        unit_path = systemd_unit_path()
        if not unit_path.is_file():
            return install_service(home=home_dir, host=host, port=port)
        res = _run_cmd(["systemctl", "--user", "restart", SYSTEMD_UNIT_NAME])
        if res.returncode != 0:
            err = (res.stderr or res.stdout).strip()
            raise RuntimeError(f"systemctl restart failed: {err}")
        time.sleep(0.4)
        return get_service_status(home=home_dir, host=host, port=port)

    raise RuntimeError("Background service restart supports macOS and Linux.")


def uninstall_service(*, home: Path | None = None) -> ServiceStatus:
    """Stop and remove Yearwheel's OS background service."""
    home_dir = resolve_home(home)

    if sys.platform == "darwin":
        plist_path = launchd_plist_path()
        _run_cmd(["launchctl", "bootout", f"{_gui_domain()}/{LAUNCHD_LABEL}"])
        if plist_path.is_file():
            plist_path.unlink()
        return get_service_status(home=home_dir)

    if sys.platform.startswith("linux"):
        unit_path = systemd_unit_path()
        _run_cmd(["systemctl", "--user", "disable", "--now", SYSTEMD_UNIT_NAME])
        if unit_path.is_file():
            unit_path.unlink()
        _run_cmd(["systemctl", "--user", "daemon-reload"])
        return get_service_status(home=home_dir)

    raise RuntimeError("Background service uninstall supports macOS and Linux.")
