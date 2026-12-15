"""Tests for cross-platform OS background service generation and management."""

from __future__ import annotations

import plistlib
import subprocess
from pathlib import Path

import pytest

from yearwheel import service_manager


def test_build_service_path_env_preserves_homebrew_and_user_bins() -> None:
    path_env = service_manager.build_service_path_env("/custom/bin:/usr/bin")
    parts = path_env.split(":")
    assert parts[0] == "/custom/bin"
    assert "/opt/homebrew/bin" in parts
    assert str(Path("~/.local/bin").expanduser()) in parts
    assert len(parts) == len(set(parts))


def test_render_launchd_plist_is_valid_xml_with_path_and_no_open(tmp_path: Path) -> None:
    raw = service_manager.render_launchd_plist(
        home_dir=tmp_path,
        python_executable="/opt/test/python",
        host="127.0.0.1",
        port=7420,
        path_env="/opt/homebrew/bin:/usr/bin",
    )
    parsed = plistlib.loads(raw)
    assert parsed["Label"] == service_manager.LAUNCHD_LABEL
    assert parsed["ProgramArguments"] == [
        "/opt/test/python",
        "-m",
        "yearwheel",
        "start",
        "--host",
        "127.0.0.1",
        "--port",
        "7420",
        "--no-open",
    ]
    assert parsed["WorkingDirectory"] == str(tmp_path)
    assert parsed["RunAtLoad"] is True
    assert parsed["KeepAlive"] is True
    assert parsed["EnvironmentVariables"]["PATH"] == "/opt/homebrew/bin:/usr/bin"
    assert parsed["EnvironmentVariables"]["YEARWHEEL_HOME"] == str(tmp_path)
    assert parsed["StandardOutPath"].endswith("data/logs/yearwheel.log")


def test_render_systemd_unit_contains_exec_start_and_restart(tmp_path: Path) -> None:
    unit = service_manager.render_systemd_unit(
        home_dir=tmp_path,
        python_executable="/usr/bin/python3",
        host="127.0.0.1",
        port=7420,
        path_env="/usr/local/bin:/usr/bin",
    )
    assert (
        "ExecStart=/usr/bin/python3 -m yearwheel start --host 127.0.0.1 --port 7420 --no-open"
        in unit
    )
    assert "Restart=on-failure" in unit
    assert f'Environment="YEARWHEEL_HOME={tmp_path}"' in unit


def test_install_status_and_uninstall_launchd_mocked(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    fake_plist = tmp_path / "LaunchAgents" / f"{service_manager.LAUNCHD_LABEL}.plist"
    calls: list[list[str]] = []

    def fake_run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
        calls.append(cmd)
        if cmd[:2] == ["launchctl", "print"]:
            return subprocess.CompletedProcess(
                cmd, 0, stdout="state = running\n\tpid = 4242\n", stderr=""
            )
        return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

    monkeypatch.setattr(service_manager.sys, "platform", "darwin")
    monkeypatch.setattr(service_manager, "launchd_plist_path", lambda: fake_plist)
    monkeypatch.setattr(service_manager, "_run_cmd", fake_run)
    monkeypatch.setattr(service_manager.time, "sleep", lambda _s: None)

    status = service_manager.install_service(home=tmp_path, port=7420)
    assert fake_plist.is_file()
    assert status.installed is True
    assert status.running is True
    assert status.pid == 4242
    assert "#token=" in status.private_url
    assert any(c[:2] == ["launchctl", "bootstrap"] for c in calls)

    after_uninstall = service_manager.uninstall_service(home=tmp_path)
    assert not fake_plist.exists()
    assert after_uninstall.installed is False
    assert after_uninstall.running is False
