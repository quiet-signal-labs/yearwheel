"""Isolated Claude Code CLI adapter (runs on the user's Claude Pro/Max subscription).

Security & Isolation:
A bare ``claude -p`` inherits the operator's ``~/.claude/CLAUDE.md``, project
instructions, hooks, skills, MCP servers, and saves transcripts. Every call here
instead runs inside a fresh empty temporary directory with:
- ``--safe-mode`` (keeps OAuth/keychain subscription login working, disables hooks/skills/CLAUDE.md)
- ``--setting-sources ""`` (ignores user/project/local settings)
- ``--tools ""`` and ``--strict-mcp-config`` (zero tools, zero MCP)
- ``--disable-slash-commands`` and ``--no-session-persistence`` (no transcripts)
- Prompt passed strictly via ``stdin`` (never argv)
- Enclosing Claude Code session env vars stripped.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
import tempfile
import time
from collections.abc import Mapping
from pathlib import Path

from yearwheel.brain.base import BrainError, BrainRequest, BrainResult, ProviderStatus

REQUIRED_FLAGS: tuple[str, ...] = (
    "--safe-mode",
    "--setting-sources",
    "--no-session-persistence",
    "--disable-slash-commands",
    "--strict-mcp-config",
    "--tools",
    "--output-format",
)

STRIPPED_ENV: tuple[str, ...] = (
    "CLAUDE_CODE_ADDITIONAL_DIRECTORIES_CLAUDE_MD",
    "CLAUDE_CODE_SIMPLE",
    "CLAUDE_CODE_ENTRYPOINT",
    "CLAUDE_CODE_SSE_PORT",
    "CLAUDE_ENV_FILE",
    "CLAUDE_PROJECT_DIR",
    "CLAUDECODE",
    "ANTHROPIC_API_KEY",  # Keep subscription mode strictly on Claude Pro/Max login
    "OLDPWD",
)

INSTALL_HINT = "Install Claude Code (https://code.claude.com) and run 'claude login'."


def find_claude(env: Mapping[str, str] | None = None) -> str | None:
    path = (os.environ if env is None else env).get("PATH")
    return shutil.which("claude", path=path)


def build_isolated_env(cwd: str, base: Mapping[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ if base is None else base)
    for key in STRIPPED_ENV:
        env.pop(key, None)
    env["PWD"] = cwd
    env["CLAUDE_CODE_SAFE_MODE"] = "1"
    return env


def build_command(executable: str, *, model: str = "") -> list[str]:
    cmd = [
        executable,
        "-p",
        "--output-format",
        "json",
        "--tools",
        "",
        "--strict-mcp-config",
        "--safe-mode",
        "--setting-sources",
        "",
        "--disable-slash-commands",
        "--no-session-persistence",
    ]
    if model.strip():
        cmd += ["--model", model.strip()]
    return cmd


def missing_isolation_flags(help_text: str) -> list[str]:
    return [
        flag
        for flag in REQUIRED_FLAGS
        if not re.search(rf"(?<![\w-]){re.escape(flag)}(?![\w-])", help_text)
    ]


def _probe_help(executable: str) -> str:
    with tempfile.TemporaryDirectory(prefix="yearwheel-claude-probe-") as tmp:
        cwd = str(Path(tmp).resolve())
        proc = subprocess.run(
            [executable, "--help"],
            cwd=cwd,
            env=build_isolated_env(cwd),
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            check=False,
        )
    if proc.returncode != 0:
        raise BrainError(
            f"Could not probe '{executable} --help' (exit {proc.returncode}).", kind="setup"
        )
    return (proc.stdout or "") + (proc.stderr or "")


def _parse_json_output(raw_stdout: str) -> tuple[str, str, int | None, int | None]:
    raw = raw_stdout.strip()
    if not raw:
        raise BrainError("Claude CLI returned an empty response.", kind="runtime")
    try:
        data = json.loads(raw)
    except ValueError:
        return raw, "", None, None
    if isinstance(data, dict):
        if data.get("is_error"):
            msg = str(data.get("result") or "Claude CLI reported an error.")
            raise BrainError(msg[:240], kind="runtime")
        text = str(data.get("result") or "").strip()
        model = str(data.get("model") or "")
        raw_usage = data.get("usage")
        usage: dict[str, object] = raw_usage if isinstance(raw_usage, dict) else {}
        raw_in = usage.get("input_tokens")
        raw_out = usage.get("output_tokens")
        in_tok: int | None = raw_in if isinstance(raw_in, int) else None
        out_tok: int | None = raw_out if isinstance(raw_out, int) else None
        return text, model, in_tok, out_tok
    return str(data), "", None, None


class ClaudeCliProvider:
    id = "claude_cli"
    label = "Claude Code CLI (Claude Pro / Max)"
    kind = "subscription_cli"

    def health_check(self) -> ProviderStatus:
        exe = find_claude()
        if not exe:
            return ProviderStatus(
                id=self.id,
                label=self.label,
                kind=self.kind,
                available=False,
                detail="Claude CLI not found on PATH.",
                setup_hint=INSTALL_HINT,
            )
        try:
            help_text = _probe_help(exe)
        except (OSError, subprocess.SubprocessError, BrainError) as exc:
            return ProviderStatus(
                id=self.id,
                label=self.label,
                kind=self.kind,
                available=False,
                detail=str(exc),
                setup_hint=INSTALL_HINT,
                executable=exe,
            )
        missing = missing_isolation_flags(help_text)
        if missing:
            return ProviderStatus(
                id=self.id,
                label=self.label,
                kind=self.kind,
                available=False,
                detail=f"Claude CLI is missing isolation flags: {', '.join(missing)}.",
                setup_hint="Run 'claude update' so Yearwheel can run calls strictly isolated.",
                executable=exe,
            )
        return ProviderStatus(
            id=self.id,
            label=self.label,
            kind=self.kind,
            available=True,
            detail="Installed & isolation flags verified (--safe-mode, --tools '').",
            executable=exe,
        )

    async def complete(self, req: BrainRequest) -> BrainResult:
        status = self.health_check()
        if not status.available or not status.executable:
            raise BrainError(f"{status.detail} {status.setup_hint}".strip(), kind="setup")

        combined_prompt = f"{req.system_prompt.strip()}\n\n---\n\n{req.user_prompt.strip()}\n"
        cmd = build_command(status.executable, model=req.model)
        started = time.monotonic()

        with tempfile.TemporaryDirectory(prefix="yearwheel-claude-") as tmp:
            cwd = str(Path(tmp).resolve())
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                cwd=cwd,
                env=build_isolated_env(cwd),
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            try:
                stdout_b, stderr_b = await asyncio.wait_for(
                    proc.communicate(combined_prompt.encode("utf-8")),
                    timeout=req.timeout_seconds,
                )
            except TimeoutError as exc:
                proc.kill()
                await proc.communicate()
                raise BrainError("Claude CLI timed out before answering.", kind="timeout") from exc

        elapsed_ms = int((time.monotonic() - started) * 1000)
        if proc.returncode != 0:
            err_tail = stderr_b.decode("utf-8", errors="replace").strip()[:220]
            if "login" in err_tail.lower() or "auth" in err_tail.lower():
                raise BrainError("Claude CLI is not signed in. Run 'claude login'.", kind="auth")
            raise BrainError(f"Claude CLI exited with code {proc.returncode}.", kind="runtime")

        text, model_used, in_tok, out_tok = _parse_json_output(
            stdout_b.decode("utf-8", errors="replace")
        )
        return BrainResult(
            text=text,
            provider=self.id,
            model=model_used or req.model or "claude-subscription",
            duration_ms=elapsed_ms,
            input_tokens=in_tok,
            output_tokens=out_tok,
        )
