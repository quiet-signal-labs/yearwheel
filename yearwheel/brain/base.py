"""Shared protocols and value types for Yearwheel's Brain Engine."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class BrainRequest:
    system_prompt: str
    user_prompt: str
    model: str = ""
    purpose: str = "chat"
    timeout_seconds: float = 90.0


@dataclass(frozen=True)
class BrainResult:
    text: str
    provider: str
    model: str
    duration_ms: int
    input_tokens: int | None = None
    output_tokens: int | None = None


@dataclass(frozen=True)
class ProviderStatus:
    id: str
    label: str
    kind: str  # "subscription_cli" | "api_key"
    available: bool
    detail: str
    setup_hint: str = ""
    executable: str | None = None


class BrainError(Exception):
    """Safe, user-facing AI invocation error (never includes credentials or raw prompts)."""

    def __init__(self, message: str, *, kind: str = "runtime") -> None:
        super().__init__(message)
        self.kind = kind


class BrainProvider(Protocol):
    id: str
    label: str
    kind: str

    def health_check(self) -> ProviderStatus: ...

    async def complete(self, req: BrainRequest) -> BrainResult: ...
