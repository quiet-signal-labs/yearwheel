"""Isolated Codex CLI adapter (runs on the user's ChatGPT Plus/Pro subscription).

Security & Isolation:
- Runs inside a fresh temporary ``CODEX_HOME`` and empty workspace directory.
- Copies an **access-only** snapshot of ``~/.codex/auth.json`` with
  ``refresh_token`` stripped so Yearwheel never mutates or rotates native login.
- Strips ``OPENAI_API_KEY`` and ``CODEX_API_KEY`` so calls stay strictly on the
  user's ChatGPT subscription rather than per-token API billing.
- Writes a strict read-only, tool-disabled ``config.toml`` inside the private
  ``CODEX_HOME`` and passes ``--sandbox read-only`` + ``--ephemeral``.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import shutil
import tempfile
import time
from collections.abc import Mapping
from pathlib import Path

from yearwheel.brain.base import BrainError, BrainRequest, BrainResult, ProviderStatus

INSTALL_HINT = "Install Codex CLI (npm i -g @openai/codex) and run 'codex login' with ChatGPT."

ENV_ALLOWLIST: frozenset[str] = frozenset(
    {
        "PATH",
        "PATHEXT",
        "SYSTEMROOT",
        "WINDIR",
        "COMSPEC",
        "TEMP",
        "TMP",
        "TMPDIR",
        "LANG",
        "LANGUAGE",
        "TZ",
        "USER",
        "USERNAME",
        "LOGNAME",
        "SSL_CERT_FILE",
        "SSL_CERT_DIR",
        "NODE_EXTRA_CA_CERTS",
        "HTTPS_PROXY",
        "HTTP_PROXY",
        "NO_PROXY",
        "ALL_PROXY",
    }
)


def native_codex_home(env: Mapping[str, str] | None = None) -> Path:
    source = os.environ if env is None else env
    override = source.get("CODEX_HOME", "").strip()
    return Path(override).expanduser() if override else Path.home() / ".codex"


def find_codex(env: Mapping[str, str] | None = None) -> str | None:
    path = (os.environ if env is None else env).get("PATH")
    return shutil.which("codex", path=path)


def _jwt_expiry(token: str) -> float | None:
    try:
        payload = token.split(".")[1]
        padded = payload + "=" * (-len(payload) % 4)
        claims = json.loads(base64.urlsafe_b64decode(padded))
    except (IndexError, ValueError, TypeError):
        return None
    exp = claims.get("exp") if isinstance(claims, dict) else None
    return float(exp) if isinstance(exp, (int, float)) and not isinstance(exp, bool) else None


def build_access_only_auth(auth_path: Path, *, now: float | None = None) -> dict[str, object]:
    """Read native ChatGPT auth.json read-only and strip refresh_token."""
    if not auth_path.is_file():
        raise BrainError(
            f"No Codex ChatGPT login found at {auth_path}. Run 'codex login' and choose Sign in with ChatGPT.",
            kind="auth",
        )
    try:
        data = json.loads(auth_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise BrainError("Could not read Codex auth.json. Run 'codex login'.", kind="auth") from exc

    tokens = data.get("tokens") if isinstance(data, dict) else None
    mode = data.get("auth_mode") if isinstance(data, dict) else None
    if (
        mode not in (None, "chatgpt")
        or not isinstance(tokens, dict)
        or not isinstance(tokens.get("access_token"), str)
        or not tokens["access_token"]
        or not isinstance(tokens.get("id_token"), str)
        or not tokens["id_token"]
    ):
        raise BrainError(
            "Codex is not signed in with a ChatGPT subscription. Run 'codex login'.",
            kind="auth",
        )

    now_ts = time.time() if now is None else now
    exp = _jwt_expiry(tokens["access_token"])
    if exp is not None and exp - now_ts < 120:
        raise BrainError(
            "Your Codex ChatGPT token has expired. Run 'codex login' or use Codex once to renew it.",
            kind="auth",
        )

    snapshot_tokens: dict[str, object] = {
        "id_token": tokens["id_token"],
        "access_token": tokens["access_token"],
        "refresh_token": "",
    }
    if isinstance(tokens.get("account_id"), str):
        snapshot_tokens["account_id"] = tokens["account_id"]
    return {
        "auth_mode": "chatgpt",
        "OPENAI_API_KEY": None,
        "tokens": snapshot_tokens,
        "last_refresh": data.get("last_refresh"),
    }


def build_private_config_toml() -> str:
    return "\n".join(
        [
            'forced_login_method = "chatgpt"',
            'cli_auth_credentials_store = "file"',
            'approval_policy = "never"',
            'sandbox_mode = "read-only"',
            'web_search = "disabled"',
            "project_doc_max_bytes = 0",
            "check_for_update_on_startup = false",
            "",
            "[agents]",
            "enabled = false",
            "",
            "[skills]",
            "include_instructions = false",
            "",
        ]
    )


def build_isolated_env(
    private_root: str, codex_home: str, base: Mapping[str, str] | None = None
) -> dict[str, str]:
    source = os.environ if base is None else base
    env: dict[str, str] = {}
    for key, value in source.items():
        upper = key.upper()
        if upper in ENV_ALLOWLIST or upper.startswith("LC_"):
            env[key] = value
    env["HOME"] = private_root
    env["CODEX_HOME"] = codex_home
    return env


def build_command(executable: str, *, output_file: str, model: str = "") -> list[str]:
    cmd = [
        executable,
        "exec",
        "--sandbox",
        "read-only",
        "--skip-git-repo-check",
        "--ephemeral",
        "-o",
        output_file,
    ]
    if model.strip():
        cmd += ["-m", model.strip()]
    cmd.append("-")  # Read prompt from stdin
    return cmd


class CodexCliProvider:
    id = "codex_cli"
    label = "Codex CLI (ChatGPT Plus / Pro)"
    kind = "subscription_cli"

    def health_check(self) -> ProviderStatus:
        exe = find_codex()
        if not exe:
            return ProviderStatus(
                id=self.id,
                label=self.label,
                kind=self.kind,
                available=False,
                detail="Codex CLI not found on PATH.",
                setup_hint=INSTALL_HINT,
            )
        auth_file = native_codex_home() / "auth.json"
        try:
            build_access_only_auth(auth_file)
        except BrainError as exc:
            return ProviderStatus(
                id=self.id,
                label=self.label,
                kind=self.kind,
                available=False,
                detail=str(exc),
                setup_hint="Run 'codex login' and sign in with ChatGPT.",
                executable=exe,
            )
        return ProviderStatus(
            id=self.id,
            label=self.label,
            kind=self.kind,
            available=True,
            detail="Installed & ChatGPT login verified (isolated CODEX_HOME, read-only).",
            executable=exe,
        )

    async def complete(self, req: BrainRequest) -> BrainResult:
        status = self.health_check()
        if not status.available or not status.executable:
            raise BrainError(f"{status.detail} {status.setup_hint}".strip(), kind="setup")

        auth_snapshot = build_access_only_auth(native_codex_home() / "auth.json")
        combined_prompt = f"{req.system_prompt.strip()}\n\n---\n\n{req.user_prompt.strip()}\n"
        started = time.monotonic()

        with tempfile.TemporaryDirectory(prefix="yearwheel-codex-") as tmp:
            root = Path(tmp).resolve()
            private_home = root / "codex-home"
            workspace = root / "workspace"
            private_home.mkdir(mode=0o700)
            workspace.mkdir(mode=0o700)
            out_file = root / "last_message.txt"

            (private_home / "config.toml").write_text(build_private_config_toml(), encoding="utf-8")
            auth_dest = private_home / "auth.json"
            fd = os.open(str(auth_dest), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            try:
                os.write(fd, json.dumps(auth_snapshot).encode("utf-8"))
            finally:
                os.close(fd)

            cmd = build_command(status.executable, output_file=str(out_file), model=req.model)
            proc = await asyncio.create_subprocess_exec(
                *cmd,
                cwd=str(workspace),
                env=build_isolated_env(str(root), str(private_home)),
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
                raise BrainError("Codex CLI timed out before answering.", kind="timeout") from exc

            text = out_file.read_text(encoding="utf-8").strip() if out_file.is_file() else ""
            if not text:
                text = stdout_b.decode("utf-8", errors="replace").strip()

        elapsed_ms = int((time.monotonic() - started) * 1000)
        if proc.returncode != 0:
            raise BrainError(f"Codex CLI exited with code {proc.returncode}.", kind="runtime")
        if not text:
            raise BrainError("Codex CLI returned an empty response.", kind="runtime")

        return BrainResult(
            text=text,
            provider=self.id,
            model=req.model or "codex-subscription",
            duration_ms=elapsed_ms,
        )
