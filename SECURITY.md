# Security Model & Reporting

Yearwheel holds deeply personal life reflections, so privacy and local security are core architectural invariants:

1. **Local-First SQLite:** All life areas, visions, goals, planner tasks, and check-ins live in a single local SQLite file (`data/yearwheel.db`). Zero telemetry, zero analytics, zero third-party cloud sync.
2. **OS Keychain Secrets:** Telegram Bot Tokens and optional API keys are stored in the native OS Keychain / Credential Manager (`keyring`), never in SQLite or git. Browser Settings only ever receive masked tail hints (`…8x2f`).
3. **Loopback Auth & Scoped Tokens:**
   - `data/dashboard-token` (`0600`) unlocks the local dashboard and exchanges for an `HttpOnly`, `SameSite=Strict` cookie.
   - `data/agent-token` (`0600`) is used exclusively by `yearwheel mcp` and is blocked by `yearwheel/mcp/policy.py` from accessing secrets, settings, or destructive deletes.
   - Strict loopback `Host` and `Origin` checks block DNS rebinding and cross-site requests.
4. **Isolated Subscription CLI Runners:** Claude Code, Codex, and Gemini CLI calls run inside empty temporary directories with tools disabled, API keys stripped, and no coding-agent transcripts or `CLAUDE.md` leakage.
5. **Single-User Telegram Allowlist:** Once paired with a one-time `YW-XXXXX` code, only your private `chat_id` is accepted; all other Telegram users are silently ignored.

## Reporting a Vulnerability
Please email **security@quietsignallabs.com** (or open a private GitHub Security Advisory) instead of posting security issues publicly.
