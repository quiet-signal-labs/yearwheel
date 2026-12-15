# Yearwheel — Universal Agent Setup & Contributing Guide (`AGENTS.md`)

This repository ships **Yearwheel**, a local-first 1-Year Life Fulfillment & AI Coaching app built by Quiet Signal Labs.

## When a User Pastes "Set up Yearwheel for me"
Follow the exact setup checklist in [`CLAUDE.md`](CLAUDE.md):
1. Silently check Python 3.11+, `.venv/`, `yearwheel/web/dist/index.html`, and run `.venv/bin/yearwheel doctor`.
2. Install missing Python/frontend dependencies automatically.
3. Never ask the user to paste Telegram tokens or API keys into chat—direct them to **Dashboard → Settings** (OS Keychain backed).
4. Have the user launch `.venv/bin/yearwheel service install` to run silently in the background (or `.venv/bin/yearwheel start` in the foreground, or `.venv/bin/yearwheel demo` for a fictional 6-month preview).

## Architecture & Engineering Conventions (For Contributors)
- **Backend:** Python 3.11+ (`FastAPI`, SQLite WAL, `pydantic`, `keyring`, `mcp`). Strictly typed (`mypy --strict`) and formatted/linted with `ruff`.
- **Frontend:** React 19 + TypeScript + Vite + Tailwind CSS v4 (`frontend/`), built into `yearwheel/web/dist/` so end users don't need Node at runtime.
- **Behavioral Attribution Standard:** Every behavioral-science mechanic in `yearwheel/services/` carries a `Behavioral Basis:` docstring referencing [`RESEARCH.md`](RESEARCH.md).
- **Before opening a PR:** Run:
  ```bash
  .venv/bin/ruff check yearwheel tests
  .venv/bin/mypy yearwheel
  .venv/bin/pytest
  cd frontend && npm run build
  ```
