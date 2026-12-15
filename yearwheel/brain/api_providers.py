"""Direct API key fallback providers (Anthropic, OpenAI, Google Gemini).

Designed for users deploying Yearwheel on 24/7 cloud hosts (Render, Fly.io,
Docker) where interactive CLI OAuth isn't available, or for users who prefer
direct pay-per-token API keys stored in the OS Keychain.
"""

from __future__ import annotations

import time

import httpx

from yearwheel.brain.base import BrainError, BrainRequest, BrainResult, ProviderStatus
from yearwheel.secrets import SecretStore


class AnthropicApiProvider:
    id = "anthropic_api"
    label = "Anthropic API (API Key)"
    kind = "api_key"
    default_model = "claude-sonnet-4-5"

    def __init__(self, secrets: SecretStore) -> None:
        self._secrets = secrets

    def health_check(self) -> ProviderStatus:
        info = self._secrets.status_for("anthropic_api_key")
        configured = bool(info["configured"])
        return ProviderStatus(
            id=self.id,
            label=self.label,
            kind=self.kind,
            available=configured,
            detail=(
                f"API key configured ({info['source']} {info['hint']})."
                if configured
                else "No Anthropic API key configured."
            ),
            setup_hint="Add your Anthropic API key below (saved to OS Keychain).",
        )

    async def complete(self, req: BrainRequest) -> BrainResult:
        api_key = self._secrets.get("anthropic_api_key")
        if not api_key:
            raise BrainError("Anthropic API key is not configured.", kind="auth")
        model = req.model.strip() or self.default_model
        started = time.monotonic()
        async with httpx.AsyncClient(timeout=req.timeout_seconds) as client:
            resp = await client.post(
                "https://api.anthropic.com/v1/messages",
                headers={
                    "x-api-key": api_key,
                    "anthropic-version": "2023-06-01",
                    "content-type": "application/json",
                },
                json={
                    "model": model,
                    "max_tokens": 1500,
                    "system": req.system_prompt,
                    "messages": [{"role": "user", "content": req.user_prompt}],
                },
            )
        elapsed_ms = int((time.monotonic() - started) * 1000)
        if resp.status_code >= 400:
            raise BrainError(f"Anthropic API error (HTTP {resp.status_code}).", kind="runtime")
        data = resp.json()
        blocks = data.get("content", [])
        text = "".join(
            b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text"
        ).strip()
        usage = data.get("usage", {})
        return BrainResult(
            text=text,
            provider=self.id,
            model=model,
            duration_ms=elapsed_ms,
            input_tokens=usage.get("input_tokens"),
            output_tokens=usage.get("output_tokens"),
        )


class OpenAiApiProvider:
    id = "openai_api"
    label = "OpenAI API (API Key)"
    kind = "api_key"
    default_model = "gpt-4.1-mini"

    def __init__(self, secrets: SecretStore) -> None:
        self._secrets = secrets

    def health_check(self) -> ProviderStatus:
        info = self._secrets.status_for("openai_api_key")
        configured = bool(info["configured"])
        return ProviderStatus(
            id=self.id,
            label=self.label,
            kind=self.kind,
            available=configured,
            detail=(
                f"API key configured ({info['source']} {info['hint']})."
                if configured
                else "No OpenAI API key configured."
            ),
            setup_hint="Add your OpenAI API key below (saved to OS Keychain).",
        )

    async def complete(self, req: BrainRequest) -> BrainResult:
        api_key = self._secrets.get("openai_api_key")
        if not api_key:
            raise BrainError("OpenAI API key is not configured.", kind="auth")
        model = req.model.strip() or self.default_model
        started = time.monotonic()
        async with httpx.AsyncClient(timeout=req.timeout_seconds) as client:
            resp = await client.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": model,
                    "messages": [
                        {"role": "system", "content": req.system_prompt},
                        {"role": "user", "content": req.user_prompt},
                    ],
                },
            )
        elapsed_ms = int((time.monotonic() - started) * 1000)
        if resp.status_code >= 400:
            raise BrainError(f"OpenAI API error (HTTP {resp.status_code}).", kind="runtime")
        data = resp.json()
        text = str(data["choices"][0]["message"]["content"]).strip()
        usage = data.get("usage", {})
        return BrainResult(
            text=text,
            provider=self.id,
            model=model,
            duration_ms=elapsed_ms,
            input_tokens=usage.get("prompt_tokens"),
            output_tokens=usage.get("completion_tokens"),
        )


class GeminiApiProvider:
    id = "gemini_api"
    label = "Google Gemini API (API Key)"
    kind = "api_key"
    default_model = "gemini-2.5-flash"

    def __init__(self, secrets: SecretStore) -> None:
        self._secrets = secrets

    def health_check(self) -> ProviderStatus:
        info = self._secrets.status_for("gemini_api_key")
        configured = bool(info["configured"])
        return ProviderStatus(
            id=self.id,
            label=self.label,
            kind=self.kind,
            available=configured,
            detail=(
                f"API key configured ({info['source']} {info['hint']})."
                if configured
                else "No Gemini API key configured."
            ),
            setup_hint="Add your Gemini API key below (saved to OS Keychain).",
        )

    async def complete(self, req: BrainRequest) -> BrainResult:
        api_key = self._secrets.get("gemini_api_key")
        if not api_key:
            raise BrainError("Gemini API key is not configured.", kind="auth")
        model = req.model.strip() or self.default_model
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        started = time.monotonic()
        async with httpx.AsyncClient(timeout=req.timeout_seconds) as client:
            resp = await client.post(
                url,
                headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
                json={
                    "systemInstruction": {"parts": [{"text": req.system_prompt}]},
                    "contents": [{"role": "user", "parts": [{"text": req.user_prompt}]}],
                },
            )
        elapsed_ms = int((time.monotonic() - started) * 1000)
        if resp.status_code >= 400:
            raise BrainError(f"Gemini API error (HTTP {resp.status_code}).", kind="runtime")
        data = resp.json()
        parts = data["candidates"][0]["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts if isinstance(p, dict)).strip()
        usage = data.get("usageMetadata", {})
        return BrainResult(
            text=text,
            provider=self.id,
            model=model,
            duration_ms=elapsed_ms,
            input_tokens=usage.get("promptTokenCount"),
            output_tokens=usage.get("candidatesTokenCount"),
        )
