"""OS Keychain secret store with environment-variable read fallback.

Security Invariant:
Secrets (Telegram Bot Token, optional LLM API keys, optional TTS upgrade keys)
are NEVER stored in SQLite or plaintext repo files. On macOS, Windows, and Linux
desktops they live in the native OS Keychain / Credential Manager via ``keyring``.
On headless cloud hosts (Docker, Render, Fly.io), reads transparently fall back
to environment variables.
"""

from __future__ import annotations

import os
import re
from collections.abc import Mapping
from typing import Protocol

import keyring
import keyring.errors

SERVICE_NAME = "yearwheel"
_REF_PATTERN = re.compile(r"^[a-z0-9:_-]{1,128}$")

# Canonical secret keys and their optional headless env-var fallbacks.
SECRET_ENV_MAP: dict[str, str] = {
    "telegram_bot_token": "YEARWHEEL_TELEGRAM_TOKEN",
    "anthropic_api_key": "ANTHROPIC_API_KEY",
    "openai_api_key": "OPENAI_API_KEY",
    "gemini_api_key": "GEMINI_API_KEY",
    "elevenlabs_api_key": "ELEVENLABS_API_KEY",
}


class KeyringBackend(Protocol):
    def get_password(self, service_name: str, username: str) -> str | None: ...
    def set_password(self, service_name: str, username: str, password: str) -> None: ...
    def delete_password(self, service_name: str, username: str) -> None: ...


class SecretStoreError(Exception):
    """Safe, user-facing secret storage error (never includes secret values)."""


class SecretStoreUnavailable(SecretStoreError):
    """Raised when no OS keychain is available on this host."""


class SecretStoreLocked(SecretStoreError):
    """Raised when the OS keychain exists but is locked or denied access."""


class MemorySecretBackend:
    """In-memory backend matching keyring's interface for isolated unit tests."""

    def __init__(self) -> None:
        self._store: dict[tuple[str, str], str] = {}

    def get_password(self, service_name: str, username: str) -> str | None:
        return self._store.get((service_name, username))

    def set_password(self, service_name: str, username: str, password: str) -> None:
        self._store[(service_name, username)] = password

    def delete_password(self, service_name: str, username: str) -> None:
        self._store.pop((service_name, username), None)

    def __repr__(self) -> str:
        return "MemorySecretBackend()"


def _validate_ref(ref: str) -> None:
    if not _REF_PATTERN.match(ref):
        raise ValueError(f"Invalid secret reference: {ref!r}")


def masked_hint(value: str | None) -> str:
    """Return a safe non-sensitive tail hint (e.g. '…8x2f'), never the full secret."""
    if not value:
        return ""
    clean = value.strip()
    if len(clean) <= 4:
        return "••••"
    return f"…{clean[-4:]}"


class SecretStore:
    """Thin abstraction over OS Keychain + optional env-var fallback."""

    def __init__(
        self,
        *,
        backend: KeyringBackend | None = None,
        env: Mapping[str, str] | None = None,
    ) -> None:
        self._backend: KeyringBackend = backend if backend is not None else keyring
        self._env: Mapping[str, str] = os.environ if env is None else env

    def get(self, ref: str) -> str | None:
        """Read a secret from Keychain first, then its canonical env fallback."""
        _validate_ref(ref)
        value: str | None = None
        try:
            value = self._backend.get_password(SERVICE_NAME, ref)
        except keyring.errors.KeyringError:
            value = None
        if value:
            return value
        env_var = SECRET_ENV_MAP.get(ref)
        if env_var:
            return self._env.get(env_var) or None
        return None

    def set(self, ref: str, value: str) -> None:
        """Store a secret in the OS Keychain without leaking it in tracebacks."""
        _validate_ref(ref)
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Secret value cannot be empty.")
        try:
            self._backend.set_password(SERVICE_NAME, ref, cleaned)
        except (keyring.errors.NoKeyringError, keyring.errors.InitError):
            raise SecretStoreUnavailable(
                "No OS keychain is available on this machine (e.g. headless Docker/Linux). "
                "Set the corresponding environment variable instead."
            ) from None
        except keyring.errors.KeyringError:
            raise SecretStoreLocked(
                "Your OS keychain is locked or refused access. Unlock it and try again."
            ) from None

    def delete(self, ref: str) -> None:
        """Remove a secret from the OS Keychain if present."""
        _validate_ref(ref)
        try:
            self._backend.delete_password(SERVICE_NAME, ref)
        except (keyring.errors.PasswordDeleteError, keyring.errors.KeyringError):
            return

    def status_for(self, ref: str) -> dict[str, object]:
        """Return safe configuration metadata for UI display (never returns raw value)."""
        _validate_ref(ref)
        keychain_val: str | None = None
        try:
            keychain_val = self._backend.get_password(SERVICE_NAME, ref)
        except keyring.errors.KeyringError:
            keychain_val = None

        if keychain_val:
            return {
                "ref": ref,
                "configured": True,
                "source": "keychain",
                "hint": masked_hint(keychain_val),
            }

        env_var = SECRET_ENV_MAP.get(ref)
        env_val = self._env.get(env_var) if env_var else None
        if env_val:
            return {
                "ref": ref,
                "configured": True,
                "source": "env",
                "hint": masked_hint(env_val),
            }

        return {
            "ref": ref,
            "configured": False,
            "source": "none",
            "hint": "",
        }

    def all_statuses(self) -> dict[str, dict[str, object]]:
        """Safe status summary for every known secret ref."""
        return {ref: self.status_for(ref) for ref in SECRET_ENV_MAP}

    def keychain_available(self) -> bool:
        try:
            self._backend.get_password(SERVICE_NAME, "__probe__")
            return True
        except keyring.errors.KeyringError:
            return False
