"""Loopback HTTP client used by ``yearwheel mcp`` with the scoped ``agent-token``."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx

from yearwheel.auth import AGENT_TOKEN_FILE, load_or_create_token
from yearwheel.instance import read_instance

NOT_RUNNING_MSG = (
    "Yearwheel's local dashboard is not running. Ask the user to start it with: yearwheel start"
)


class CoreUnavailableError(Exception):
    """Raised when the local Yearwheel loopback server is unreachable."""


def _base_url(host: str, port: int) -> str:
    formatted = f"[{host}]" if ":" in host and not host.startswith("[") else host
    return f"http://{formatted}:{port}"


class CoreClient:
    """Calls the running local Yearwheel API authenticated as the scoped agent."""

    def __init__(
        self,
        data_dir: Path,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
    ) -> None:
        self.data_dir = Path(data_dir)
        self._transport = transport

    def _client(self, base: str, timeout: float = 15.0) -> httpx.AsyncClient:
        extra: dict[str, Any] = {"transport": self._transport} if self._transport else {}
        return httpx.AsyncClient(base_url=base, timeout=timeout, **extra)

    async def _verified_connection(self) -> tuple[str, str]:
        info = read_instance(self.data_dir)
        if info is None:
            raise CoreUnavailableError(NOT_RUNNING_MSG)
        base = _base_url(info.host, info.port)
        try:
            async with self._client(base) as client:
                resp = await client.get("/api/instance")
            ok = resp.status_code == 200 and resp.json().get("instance_id") == info.instance_id
        except (httpx.HTTPError, ValueError, OSError) as exc:
            raise CoreUnavailableError(NOT_RUNNING_MSG) from exc
        if not ok:
            raise CoreUnavailableError(NOT_RUNNING_MSG)

        token = load_or_create_token(self.data_dir / AGENT_TOKEN_FILE)
        return base, token

    async def request(
        self, method: str, path: str, *, json_body: dict[str, object] | None = None
    ) -> dict[str, object]:
        base, token = await self._verified_connection()
        try:
            async with self._client(base) as client:
                resp = await client.request(
                    method,
                    path,
                    json=json_body,
                    headers={"Authorization": f"Bearer {token}"},
                )
        except (httpx.HTTPError, OSError) as exc:
            raise CoreUnavailableError(NOT_RUNNING_MSG) from exc

        data = resp.json() if resp.content else {}
        if resp.status_code >= 400:
            detail = data.get("detail") if isinstance(data, dict) else resp.text
            raise RuntimeError(f"Yearwheel API error ({resp.status_code}): {detail}")
        return data if isinstance(data, dict) else {"result": data}
