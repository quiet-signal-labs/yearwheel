"""Isolated Gemini CLI adapter (runs on the user's Google AI / Gemini CLI OAuth login).

Security & Isolation:
- Runs headless via ``gemini -p "" --output-format json`` with prompt on ``stdin``.
- Executes in a fresh empty temporary working directory so local repo context
  cannot leak into life-coaching prompts.
- Strips ``GEMINI_API_KEY`` and ``GOOGLE_API_KEY`` in subscription mode so calls
  use the user's Gemini CLI OAuth session rather than per-token API billing.
"""

from __future__ import annotations

import asyncio
import json
import os
import shutil
import subprocess
import tempfile
import time
from collections.abc import Mapping
from pathlib import Path

from yearwheel.brain.base import BrainError, BrainRequest, BrainResult, ProviderStatus

INSTALL_HINT = "Install Gemini CLI (npm i -g @google/gemini-cli) and sign in by running 'gemini'."

STRIPPED_ENV: tuple[str, ...] = (
    "GEMINI_API_KEY",
    "GOOGLE_API_KEY",
    "OLDPWD",
)


def find_gemini(env: Mapping[str, str] | None = None) -> str | None:
    path = (os.environ if env is None else env).get("PATH")
    return shutil.which("gemini", path=path)


def build_isolated_env(cwd: str, base: Mapping[str, str] | None = None) -> dict[str, str]:
    env = dict(os.environ if base is None else base)
    for key in STRIPPED_ENV:
        env.pop(key, None)
    env["PWD"] = cwd
    return env


def build_command(executable: str, *, model: str = "") -> list[str]:
    cmd = [executable, "-p", "", "--output-format", "json"]
    if model.strip():
        cmd += ["-m", model.strip()]
    return cmd


class GeminiCliProvider:
    id = "gemini_cli"
    label = "Gemini CLI (Google AI / OAuth)"
    kind = "subscription_cli"

    def health_check(self) -> ProviderStatus:
        exe = find_gemini()
        if not exe:
            return ProviderStatus(
                id=self.id,
                label=self.label,
                kind=self.kind,
                available=False,
                detail="Gemini CLI not found on PATH.",
                setup_hint=INSTALL_HINT,
            )
        try:
            with tempfile.TemporaryDirectory(prefix="yearwheel-gemini-probe-") as tmp:
                cwd = str(Path(tmp).resolve())
                proc = subprocess.run(
                    [exe, "--help"],
                    cwd=cwd,
                    env=build_isolated_env(cwd),
                    stdin=subprocess.DEVNULL,
                    capture_output=True,
                    text=True,
                    timeout=15,
                    check=False,
                )
        except (OSError, subprocess.SubprocessError) as exc:
            return ProviderStatus(
                id=self.id,
                label=self.label,
                kind=self.kind,
                available=False,
                detail=f"Could not run Gemini CLI ({type(exc).__name__}).",
                setup_hint=INSTALL_HINT,
                executable=exe,
            )
        if proc.returncode != 0:
            return ProviderStatus(
                id=self.id,
                label=self.label,
                kind=self.kind,
                available=False,
                detail="Gemini CLI failed its help check.",
                setup_hint=INSTALL_HINT,
                executable=exe,
            )
        return ProviderStatus(
            id=self.id,
            label=self.label,
            kind=self.kind,
            available=True,
            detail="Installed & headless JSON mode ready (isolated temp workspace).",
            executable=exe,
        )

    async def complete(self, req: BrainRequest) -> BrainResult:
        status = self.health_check()
        if not status.available or not status.executable:
            raise BrainError(f"{status.detail} {status.setup_hint}".strip(), kind="setup")

        combined_prompt = f"{req.system_prompt.strip()}\n\n---\n\n{req.user_prompt.strip()}\n"
        cmd = build_command(status.executable, model=req.model)
        started = time.monotonic()

        with tempfile.TemporaryDirectory(prefix="yearwheel-gemini-") as tmp:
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
                stdout_b, _ = await asyncio.wait_for(
                    proc.communicate(combined_prompt.encode("utf-8")),
                    timeout=req.timeout_seconds,
                )
            except TimeoutError as exc:
                proc.kill()
                await proc.communicate()
                raise BrainError("Gemini CLI timed out before answering.", kind="timeout") from exc

        elapsed_ms = int((time.monotonic() - started) * 1000)
        if proc.returncode != 0:
            raise BrainError(f"Gemini CLI exited with code {proc.returncode}.", kind="runtime")

        raw = stdout_b.decode("utf-8", errors="replace").strip()
        text = raw
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict) and isinstance(parsed.get("response"), str):
                text = parsed["response"].strip()
        except ValueError:
            pass

        if not text:
            raise BrainError("Gemini CLI returned an empty response.", kind="runtime")

        return BrainResult(
            text=text,
            provider=self.id,
            model=req.model or "gemini-subscription",
            duration_ms=elapsed_ms,
        )
