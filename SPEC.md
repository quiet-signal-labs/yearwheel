# Yearwheel — End-to-End Product & Engineering Specification

> **Status:** Locked v1.0 (Signed off — ready for Phase 0 implementation)  
> **Organization:** Quiet Signal Labs  
> **Repository:** `yearwheel` (open-source, local-first)  
> **Research Foundation:** [RESEARCH.md](RESEARCH.md) (7 peer-reviewed behavioral science & HCI pillars)  
> **Primary Stack:** Python 3.11+ (FastAPI, SQLite, Official MCP Python SDK) + React 19 / TypeScript / Vite / Tailwind CSS

---

## 1. Product Vision & Philosophy

**Yearwheel** is a free, open-source, local-first **1-Year Life Fulfillment & Coaching App**.

Most Wheel of Life tools stop at a static spider chart. Yearwheel connects the entire cascade from honest self-assessment down to daily action—and closes the loop with a calm, persistent AI life coach that checks in over Telegram or in-app chat:

```text
11-Area Wheel of Life (Measure All 11 · Spotlight 2–3 per Quarter)
        │
        ▼
  1-Year Vision  +  WOOP (Main Obstacle + If-Then Plan)
        │
        ▼
  Quarterly Themes & Promises  (tagged to Spotlight life areas)
        │
        ▼
  Daily Planner, Flexible Streaks & Grace Passes  (zero-guilt Fresh Start)
        │
        ▼
  Autonomy-Supportive Coach (Telegram Text/Voice) + Weekly Buddy Card
        │
        ▼
  12-Month Trajectory Graph (0 → 110) + Habit → Wheel Correlations
```

### Core Engineering Principles
1. **Privacy by architecture:** People only write honestly about *Love & Romance*, *Self-Worth*, *Finance*, and *Spirituality* when they own the data. Everything lives in a single local SQLite file on the user's machine. Zero telemetry, zero vendor lock-in.
2. **Deterministic first, agentic for judgment:** Streak math, Grace Pass accounting, midnight routine rollovers, score aggregation, Habit → Wheel correlations, 12-month trend calculations, and adaptive check-in scheduling are 100% deterministic Python/SQL. The AI coach is reserved strictly for interviewing, reflection, synthesis, and compassionate accountability.
3. **Zero per-token surprise bills:** Inspired by local subscription-backed agent architectures, Yearwheel runs its coach through the user's **existing Claude, ChatGPT (Codex), or Gemini CLI subscription** out of the box—with clean **direct API key fallback** for users who prefer pay-per-token or deploy to a cloud host for 24/7 uptime.
4. **Zero `.env` editing for end users:** The dashboard launches cleanly with zero configuration and provides an intuitive **Settings & Secrets** UI backed by the OS Keychain. Non-technical users can also copy-paste one prompt to their AI agent (`CLAUDE.md` / `AGENTS.md`) to handle installation end to end.
5. **Evidence-backed behavioral engineering:** Every retention and coaching mechanic is grounded in peer-reviewed research ([RESEARCH.md](RESEARCH.md)), and key modules/functions carry explicit inline `Behavioral Basis:` docstring citations so contributors and reviewers understand *why* each rule exists.
6. **Showcase-grade craftsmanship:** Modular architecture, strict typing, comprehensive test coverage, and Level-10 visual design built to represent Quiet Signal Labs publicly.

---

## 2. Core Features (v1 Full Cascade)

### 2.1 Wheel of Life
- **Default 11 Areas** (11 × 10 = **110 max score**; users can rename, reorder, add, or archive areas, and the max score dynamically adjusts to `N × 10`):
  1. Health & Fitness
  2. Family & Friends
  3. Love & Romance
  4. Fun & Recreation
  5. Spirituality
  6. Energetics
  7. Self-Worth
  8. Physical Environment
  9. Career
  10. Finance & Wealth
  11. Contribution & Purpose
- **Scoring:** `0.0` to `10.0` in `0.5` increments.
- **Quarterly Spotlight Focus (2–3 Priority Areas):** All 11 areas are scored monthly so nothing silently decays, while each quarter the user designates **2–3 Spotlight Areas** (*Active Focus*) and leaves the remaining 8–9 on *Maintain* (*Dalton & Spiller, 2012, JCR* — prevents multi-goal commitment collapse). Spotlight slices render in full accent color; *Maintain* slices render in a calmer muted tint.
- **Interactive Visualization (Delta-First Framing):** Custom animated radial/polar area wheel with:
  - **Momentum-first header:** Leads with personal delta (`+14.5 pts since Month 1`) alongside `X / 110` so a low starting score feels like a starting line rather than a failing grade (*ACM CHI Personal Informatics*).
  - Hover/click inspection showing current score, delta vs. baseline, 1-year vision snippet, linked Quarterly Theme/If-Then Plan, and active Daily Routines right beside the slice.
  - Direct click/slider scoring and **"Compare Month 1 Baseline"** ghost overlay.

### 2.2 12-Month Fulfillment Trajectory Graph & Correlation Insights
- **X-axis:** 12 monthly ticks representing the user's 1-year challenge (e.g., `M1`–`M12` labeled with actual calendar months starting from their challenge start date).
- **Y-axis:** `0` to `110` (or `N × 10`), clearly framed around moving **"up and to the right"**.
- **Views & Actionable Synthesis (*ACM CHI Personal Informatics*):**
  - Composite fulfillment score curve with smooth area fill, milestone dots, and click-to-inspect monthly snapshots.
  - Toggleable per-area filter/sparklines.
  - **Deterministic Habit → Wheel Correlation Chips:** Surfaces cross-domain cause-and-effect directly from SQLite (e.g., *"Health routines hit 82% this month → Health rose 4.0 → 6.5"*).
  - **Today's Lever:** One compact actionable bridge linking the user's active Spotlight gap directly to today's highest-impact task.

### 2.3 1-Year Vision
- One clear, personal, present-tense statement per life area describing what life looks like 12 months from now.
- Displayed alongside current scores so the gap between *where you are* and *where you're going* is always visible.
- Full edit history (versioned snapshots when refined during quarterly reviews).

### 2.4 Quarterly Themes & WOOP Execution Plans
- Organized by quarter (e.g., `Q1 2027 · by Mar 31`).
- 2–4 thematic goal cards anchored primarily to the quarter's **2–3 Spotlight Areas** (e.g., *"1. Keep small promises"*, *"2. Be around people"*).
- Each theme includes:
  - Tagged **Wheel of Life areas** it lifts + concrete checkable milestones (`2 of 4`).
  - **WOOP Micro-Fields** (*Oettingen & Mayer, 2002; Wang et al., 2021; Gollwitzer & Sheeran, 2006*):
    - **Main Obstacle:** The primary internal barrier that usually derails this theme.
    - **If-Then Trigger:** Concrete implementation intention (`"If [situation/trigger], then I will [tiny action]"`).

### 2.5 Daily Planner, Flexible Streaks, Grace Passes & Fresh Start
- **Week Strip:** 7-day selector (`Sun`–`Sat`) with per-day completion progress bars, active day highlight, and `← Week | Today | Week →` navigation.
- **Time-of-Day Sections:** `Just for this day`, `Morning`, `Mid-Day`, `Evening`.
- **Recurring Daily & Weekly Routines:** Materialized deterministically at local midnight (user's IANA timezone). Supports both daily routines and **weekly cadence targets** (e.g., `4 of 7 days`) so rest days never break momentum.
- **Flexible Streak Engine + Monthly Grace Passes (Emergency Reserves):**
  - Grounded in *Silverman & Barasch (2023, JCR)* and *Sharif & Shu (2017, JMR)*: every user receives **2 Monthly Grace Passes** (configurable) that protect a streak on an unavoidable off-day instead of snapping to zero and triggering abandonment.
  - Explicitly celebrates the **Day-7 Momentum Milestone** (*Duolingo retention anchor: 2.4× return likelihood*).
- **Zero-Guilt Fresh Start Re-Entry (*Epstein et al.; Dai, Milkman & Riis, 2014*):** Returning after 4+ inactive days shows a calm **Fresh Start** card (never a wall of red missed days), letting the user sweep stale tasks in one click and choose 1 tiny win for today.
- **Coming Up Sidebar:** Future-dated items (`Date`, `Section`, `What`) with relative countdowns that automatically land on their scheduled date.
- **Goal & Area Linkage:** Daily tasks/routines link to Quarterly Themes or Life Areas to power deterministic Habit → Wheel correlation insights.

### 2.6 Agentic Life Coach & Weekly Accountability
- **Guided WOOP Onboarding Interview:**
  - Conversational interview covering all 11 areas (1–2 areas per turn, never a 30-question form).
  - Extracts 0–10 baselines, drafts the 1-Year Vision, helps select **2–3 Q1 Spotlight Areas**, builds WOOP Themes (Obstacle + If-Then Plan), and suggests 3–5 manageable starter routines.
  - Produces a **Review & Confirm Proposal Card** before writing anything to SQLite.
- **Autonomy-Supportive Coaching Voice (*Deci & Ryan SDT*):**
  - Never uses controlling/shaming language (*"You failed / You should"*). Always acknowledges context and offers **2 concrete low-friction choices** (e.g., *"Want to do a 10-minute version tonight, or spend a Grace Pass and reset fresh tomorrow?"*).
- **Check-In Cadences & Weekly Buddy Card (*Harkin et al., 2016; Matthews*):**
  - **Daily Check-In (Morning / Evening):** Quick 60-second pulse with natural-language evening task check-offs and optional `[Spend Grace Pass]` tap.
  - **Weekly Progress Report (Sunday/Monday Fresh Start):** Core retention anchor summarizing streaks, Habit → Wheel signals, and 2 sharp coaching questions—plus an optional 1-click **"Copy Weekly Buddy Card"** (local-only text/image card hiding private journal notes so users can optionally share progress with a friend without cloud accounts).
  - **Monthly Wheel Re-Score:** Walks through re-rating all 11 areas `0–10`, logs the official monthly tick onto the 12-Month Trajectory Graph, and contrasts progress against the 1-Year Vision.

---

## 3. High-Level System Architecture

```text
┌──────────────────────────────────────────────────────────────────────────────┐
│                         USER INTERFACES (LOCAL)                              │
│                                                                              │
│  ┌────────────────────────┐  ┌─────────────────────┐  ┌───────────────────┐  │
│  │ Localhost Web Dashboard│  │   Telegram Client   │  │ External AI Apps  │  │
│  │ React + Vite + Tailwind│  │  (Phone / Desktop)  │  │ Claude / Codex /  │  │
│  │  http://127.0.0.1:7420 │  │   (Long Polling)    │  │ Antigravity (MCP) │  │
│  └───────────┬────────────┘  └──────────┬──────────┘  └─────────┬─────────┘  │
└──────────────┼──────────────────────────┼───────────────────────┼────────────┘
               │ Bearer dashboard-token   │ Bot API (outbound)    │ stdio MCP
               ▼                          ▼                       ▼
┌──────────────────────────────────────────────────────────────────────────────┐
│                      YEARWHEEL CORE (PYTHON 3.11+)                           │
│                                                                              │
│  ┌─────────────────────────┐  ┌──────────────────┐  ┌─────────────────────┐  │
│  │  FastAPI Loopback API   │  │  Telegram Bridge │  │  Local MCP Server   │  │
│  │  + Auth & Origin Guards │  │  + Pairing Gate  │  │  (yearwheel mcp)    │  │
│  │  + Static React Bundle  │  │                  │  │  uses agent-token   │  │
│  └────────────┬────────────┘  └────────┬─────────┘  └──────────┬──────────┘  │
│               └────────────────────────┼───────────────────────┘             │
│                                        ▼                                     │
│  ┌────────────────────────────────────────────────────────────────────────┐  │
│  │                    DETERMINISTIC DOMAIN SERVICES                       │  │
│  │  WheelService · TrajectoryService · VisionService · GoalService        │  │
│  │  PlannerService (rollover + streaks) · CheckinScheduler (catch-up)     │  │
│  └───────────────┬─────────────────────────────────────┬──────────────────┘  │
│                  │                                     │                     │
│                  ▼                                     ▼                     │
│  ┌──────────────────────────────┐     ┌───────────────────────────────────┐  │
│  │     SQLite (WAL Mode)        │     │      AGENTIC COACH ENGINE         │  │
│  │   data/yearwheel.db          │     │  Prompts (editable Markdown)      │  │
│  │   + OS Keychain (keyring)    │     │  Proposal/Action Validator        │  │
│  │     for Telegram & API keys  │     │  Unified BrainProvider Interface  │  │
│  └──────────────────────────────┘     └─────────────────┬─────────────────┘  │
│                                                         │                    │
│        ┌────────────────────────┬───────────────────────┼────────────┐       │
│        ▼                        ▼                       ▼            ▼       │
│  ┌───────────┐           ┌────────────┐          ┌────────────┐ ┌─────────┐  │
│  │ Claude CLI│           │ Codex CLI  │          │ Gemini CLI │ │ API Key │  │
│  │(Pro/Max)  │           │(ChatGPT)   │          │(Google AI) │ │Fallback │  │
│  └───────────┘           └────────────┘          └────────────┘ └─────────┘  │
└──────────────────────────────────────────────────────────────────────────────┘
```

### Architectural Decisions
- **Single-command local runtime:** Running `yearwheel start` launches one clean async Python process (`uvicorn` + FastAPI lifespan) that serves the pre-built React frontend, REST/SSE API, deterministic catch-up scheduler, and Telegram long-polling loop (if configured).
- **Frontend build packaging:** Contributors develop the frontend with Vite HMR (`npm run dev`), while releases/builds compile `frontend/dist/` into `yearwheel/web/dist/` so end users **do not need Node.js** just to run the Python app (Node is only needed if they install npm-based CLIs like Codex/Gemini CLI, which is handled independently).
- **Strict module boundaries:** No god-files. Database access lives in `storage/repositories/`, business rules live in `services/`, HTTP schemas live in `api/routes/`, and AI adapters live in `brain/providers/`.

---

## 4. Repository & Folder Structure

```text
yearwheel/
├── README.md                          # Clear pitch, "Copy to your agent" setup, quickstart, screenshots
├── CLAUDE.md                          # Agent-guided setup & troubleshooting instructions (Claude Code)
├── AGENTS.md                          # Universal agent-guided setup instructions (Codex, Antigravity, Cursor)
├── SPEC.md                            # This end-to-end specification
├── RESEARCH.md                        # Peer-reviewed behavioral science & HCI citations backing core mechanics
├── LICENSE                            # MIT License
├── CONTRIBUTING.md                    # Dev setup, PR rules, no real personal data policy
├── SECURITY.md                        # Local security model & vulnerability reporting
├── pyproject.toml                     # Hatchling/uv package metadata, deps, CLI entrypoint `yearwheel`
├── Dockerfile                         # Optional 24/7 cloud container image
├── docker-compose.yml                 # Local/VPS Docker Compose setup
├── render.yaml                        # One-click optional Render blueprint (persistent disk + API key mode)
│
├── prompts/                           # Editable Markdown prompts (copied to user home on first run)
│   ├── coach_system.md                # Core coaching voice, boundaries, formatting rules
│   ├── onboarding_interview.md        # 11-area structured discovery & proposal extraction
│   ├── daily_checkin.md               # Morning kickoff & evening task reconciliation
│   ├── weekly_review.md               # Pattern analysis, streak celebration, next-week adjustment
│   └── monthly_wheel.md               # Guided 0–10 re-scoring & 1-year vision comparison
│
├── yearwheel/                         # Python backend package
│   ├── __init__.py
│   ├── __main__.py                    # Enables `python -m yearwheel`
│   ├── cli.py                         # Typer/Click CLI: start, dashboard, mcp, connect, demo, doctor, export
│   ├── config.py                      # Paths, YAML/JSON user settings, timezone, port, budget caps
│   ├── home.py                        # Home directory resolution (YEARWHEEL_HOME, repo checkout, OS AppData)
│   ├── secrets.py                     # OS Keychain (`keyring`) wrapper + env fallback + MemorySecretBackend
│   ├── auth.py                        # Loopback token auth (dashboard-token vs scoped agent-token), Origin checks
│   ├── instance.py                    # Active server discovery file (host, port, instance UUID, pid)
│   │
│   ├── storage/
│   │   ├── __init__.py
│   │   ├── db.py                      # SQLite connection factory (WAL, foreign_keys=ON, busy_timeout)
│   │   ├── migrations.py              # Forward-only numbered SQL migration runner
│   │   ├── migrations_sql/
│   │   │   └── 001_initial.sql        # Full initial schema
│   │   └── repositories/
│   │       ├── areas.py               # Life areas & vision versions
│   │       ├── wheel.py               # Snapshots, area scores, 12-month trajectory queries
│   │       ├── goals.py               # Quarterly themes & milestones
│   │       ├── planner.py             # Daily tasks, routines, coming-up items, streak queries
│   │       ├── coach.py               # Conversations, proposals, check-in schedules & logs
│   │       └── settings.py            # Non-secret app preferences & challenge metadata
│   │
│   ├── services/                      # Pure deterministic domain logic (with inline research citations)
│   │   ├── wheel_service.py           # Score validation, deltas, Spotlight filtering, 12-tick 0–110 series
│   │   ├── planner_service.py         # Midnight rollover, flexible streaks, Grace Passes, Fresh Start detection
│   │   ├── goal_service.py            # Quarterly WOOP themes, milestone progress, area-impact tagging
│   │   ├── insights_service.py        # Deterministic Habit -> Wheel correlations & "Today's Lever" calculation
│   │   ├── buddy_card_service.py      # Optional local-only shareable Weekly Buddy Card formatter
│   │   ├── proposal_service.py        # Validate & atomically apply coach proposals after user approval
│   │   ├── scheduler_service.py       # Catch-up scheduler + adaptive anti-fatigue cadence + Fresh Start landmarks
│   │   ├── export_service.py          # JSON / Markdown full-data export & backup
│   │   └── demo_service.py            # Realistic fictional 6-month seed dataset for instant preview
│   │
│   ├── brain/                         # Model-agnostic AI execution layer
│   │   ├── __init__.py
│   │   ├── base.py                    # BrainProvider Protocol, BrainRequest, BrainResult, BrainError
│   │   ├── router.py                  # Provider resolution, quota/budget guard, quiet hours
│   │   ├── claude_cli.py              # Isolated Claude Code CLI runner (subscription-backed)
│   │   ├── codex_cli.py               # Isolated Codex CLI runner (ChatGPT subscription-backed)
│   │   ├── gemini_cli.py              # Isolated Gemini CLI runner (Google AI subscription-backed)
│   │   └── api_providers.py           # Direct API fallback (Anthropic, OpenAI, Google Gemini via httpx)
│   │
│   ├── coach/                         # Agentic coaching workflows
│   │   ├── __init__.py
│   │   ├── engine.py                  # Context assembly (SQLite summary -> prompt -> structured reply)
│   │   ├── onboarding.py              # Multi-turn onboarding interview state machine
│   │   ├── checkins.py                # Daily, weekly, and monthly check-in generators & reply parsers
│   │   └── schemas.py                 # Pydantic schemas for structured proposals & task updates
│   │
│   ├── telegram/
│   │   ├── __init__.py
│   │   ├── bot.py                     # Async long-polling Telegram Bot API client (httpx, zero webhooks)
│   │   ├── pairing.py                 # One-time pairing code generation & chat_id allowlist enforcement
│   │   ├── formatter.py               # Clean Telegram MarkdownV2 formatting + inline quick-reply buttons
│   │   └── voice.py                   # Optional TTS (local Kokoro/Piper or ElevenLabs/OpenAI) -> OGG/Opus sendVoice
│   │
│   ├── mcp/
│   │   ├── __init__.py
│   │   ├── server.py                  # Official Python MCP stdio server (`yearwheel mcp`)
│   │   ├── client.py                  # Loopback HTTP client using scoped `agent-token`
│   │   ├── policy.py                  # Explicit allowlist of agent-permitted API routes
│   │   └── connect.py                 # `yearwheel connect` auto-installer for Claude/Codex/Antigravity
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── app.py                     # FastAPI factory, lifespan (scheduler + telegram), SPA static serving
│   │   ├── deps.py                    # Dependency injection (DB, services, auth scopes)
│   │   └── routes/
│   │       ├── health.py              # /api/instance, /api/health, /api/doctor
│   │       ├── wheel.py               # Life areas, scores, snapshots, 12-month trajectory
│   │       ├── vision.py              # 1-Year Vision CRUD & history
│   │       ├── goals.py               # Quarterly themes & milestones
│   │       ├── planner.py             # Week view, daily tasks, routines, coming-up, streaks
│   │       ├── coach.py               # In-app coach chat, onboarding flow, proposal confirm/reject
│   │       └── settings.py            # Preferences, provider test, keychain secret writes, Telegram pairing
│   │
│   └── web/
│       └── dist/                      # Pre-built React SPA assets (gitignored in dev, built in package)
│
├── frontend/                          # React + TypeScript + Vite SPA
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── index.html
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── styles/
│       │   ├── tokens.css             # Level-10 semantic design tokens (light + dark)
│       │   └── globals.css            # Typography, subtle paper texture/hairlines, motion rules
│       ├── api/                       # Typed fetch client + TanStack Query hooks
│       ├── components/
│       │   ├── layout/                # App shell, navigation rail/dock, theme toggle, setup banner
│       │   ├── wheel/                 # Interactive SVG WheelChart (Spotlight + baseline), ScoreDrawer, LeverBar
│       │   ├── trajectory/            # 12-Month 0–110 TrajectoryChart (SVG), CorrelationChips, AreaSparklines
│       │   ├── vision/                # 1-Year Vision editorial list & inline editor
│       │   ├── goals/                 # Quarterly WOOP Theme cards (Obstacle + If-Then), area tags, milestones
│       │   ├── planner/               # WeekStrip, DailyNotebook, FlexibleStreakBadge, GracePassModal, FreshStartCard, ComingUpPanel
│       │   ├── coach/                 # CoachDrawer/Page, OnboardingWizard, ProposalApprovalCard, BuddyCardModal
│       │   └── settings/              # BrainProviderCard, SecretInput, TelegramVoiceWizard, McpConnectCard
│       └── pages/
│           ├── WheelPage.tsx          # Wheel + 12-Month Trajectory + Vision + Quarterly Goals
│           ├── PlannerPage.tsx        # Daily Planner + Week Strip + Coming Up + Routines
│           ├── CoachPage.tsx          # Conversational Coach + Check-In History + Proposals
│           └── SettingsPage.tsx       # AI Provider, Keychain Secrets, Telegram, Schedule, MCP, Export
│
├── docs/
│   ├── how-it-works.md                # Deterministic vs. agentic architecture explained
│   ├── providers.md                   # Claude CLI, Codex CLI, Gemini CLI & API key setup
│   ├── telegram.md                    # 2-minute BotFather walkthrough with screenshots
│   ├── mcp.md                         # Using Yearwheel inside Claude Desktop, Codex, Antigravity
│   └── hosting.md                     # Optional 24/7 deployment guide (Render, Fly.io, Docker)
│
└── tests/
    ├── conftest.py                    # Temp SQLite DB, MemorySecretBackend, FakeBrainProvider
    ├── test_migrations.py
    ├── test_wheel_and_trajectory.py
    ├── test_planner_and_streaks.py
    ├── test_scheduler_catchup.py
    ├── test_brain_isolation.py        # Verifies CLI flags, env stripping, zero leakage
    ├── test_coach_proposals.py
    ├── test_telegram_pairing.py
    ├── test_auth_and_secrets.py
    └── test_mcp_server_and_policy.py
```

---

## 5. SQLite Database Schema

Stored at `<YEARWHEEL_HOME>/data/yearwheel.db` with `PRAGMA journal_mode = WAL; PRAGMA foreign_keys = ON;`.  
**No secrets are ever stored in SQLite.**

```sql
-- 1. Challenge & User Profile (single-user local app, row id = 1)
CREATE TABLE profile (
    id                  INTEGER PRIMARY KEY CHECK (id = 1),
    display_name        TEXT NOT NULL DEFAULT '',
    timezone            TEXT NOT NULL DEFAULT 'UTC',
    challenge_title     TEXT NOT NULL DEFAULT 'My 1-Year Challenge',
    challenge_start     TEXT NOT NULL,          -- ISO date YYYY-MM-DD (Month 1 anchor)
    onboarding_status   TEXT NOT NULL DEFAULT 'not_started', -- not_started | in_progress | completed
    theme_mode          TEXT NOT NULL DEFAULT 'system',      -- light | dark | system
    brain_provider      TEXT NOT NULL DEFAULT 'claude_cli',  -- claude_cli | codex_cli | gemini_cli | anthropic_api | openai_api | gemini_api
    brain_model         TEXT NOT NULL DEFAULT '',            -- optional explicit override
    daily_call_cap      INTEGER NOT NULL DEFAULT 30,
    quiet_hours_start   TEXT NOT NULL DEFAULT '22:00',       -- HH:MM local
    quiet_hours_end     TEXT NOT NULL DEFAULT '07:00',
    telegram_chat_id    TEXT,                                -- bound after pairing; NULL if unpaired
    coach_tone          TEXT NOT NULL DEFAULT 'warm_mentor', -- warm_mentor | direct_accountability | calm_stoic
    voice_mode          TEXT NOT NULL DEFAULT 'off',         -- off | voice_and_text | voice_only
    voice_provider      TEXT NOT NULL DEFAULT 'local_kokoro',-- local_kokoro | openai_tts | elevenlabs
    voice_id            TEXT NOT NULL DEFAULT '',            -- provider-specific voice preset/ID
    voice_triggers_json TEXT NOT NULL DEFAULT '["daily_morning","daily_evening","weekly","monthly"]',
    monthly_grace_quota INTEGER NOT NULL DEFAULT 2,          -- Emergency Reserves per month (Sharif & Shu, 2017)
    cadence_state       TEXT NOT NULL DEFAULT 'normal',      -- normal | downshifted (adaptive anti-fatigue)
    missed_pings_count  INTEGER NOT NULL DEFAULT 0,          -- auto-downshifts at >= 3 ignored daily check-ins
    last_active_date    TEXT,                                -- YYYY-MM-DD; triggers Fresh Start UI after >= 4 quiet days
    created_at          TEXT NOT NULL,
    updated_at          TEXT NOT NULL
);

-- 2. Customizable Wheel of Life Areas (seeded with 11 default areas)
CREATE TABLE life_areas (
    id                  TEXT PRIMARY KEY,       -- slug e.g. 'health-fitness'
    name                TEXT NOT NULL,
    description         TEXT NOT NULL DEFAULT '',
    color_token         TEXT NOT NULL DEFAULT 'accent',
    sort_order          INTEGER NOT NULL,
    is_archived         INTEGER NOT NULL DEFAULT 0,
    created_at          TEXT NOT NULL
);

-- 3. 1-Year Vision per Life Area (versioned)
CREATE TABLE vision_entries (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    area_id             TEXT NOT NULL REFERENCES life_areas(id),
    challenge_year      INTEGER NOT NULL,       -- e.g. 2027
    statement           TEXT NOT NULL,
    is_current          INTEGER NOT NULL DEFAULT 1,
    created_at          TEXT NOT NULL
);

-- 4. Wheel of Life Snapshots (baseline, monthly official ticks, ad-hoc check-ins)
CREATE TABLE wheel_snapshots (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    recorded_date       TEXT NOT NULL,          -- YYYY-MM-DD in user local tz
    month_index         INTEGER,                -- 1..12 for official challenge ticks, NULL for ad-hoc
    kind                TEXT NOT NULL,          -- baseline | monthly | weekly | manual
    total_score         REAL NOT NULL,          -- deterministic sum of area scores
    max_possible_score  REAL NOT NULL,          -- deterministic active_area_count * 10
    reflection_note     TEXT NOT NULL DEFAULT '',
    created_at          TEXT NOT NULL
);

CREATE TABLE wheel_snapshot_scores (
    snapshot_id         INTEGER NOT NULL REFERENCES wheel_snapshots(id) ON DELETE CASCADE,
    area_id             TEXT NOT NULL REFERENCES life_areas(id),
    score               REAL NOT NULL CHECK (score >= 0.0 AND score <= 10.0),
    note                TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (snapshot_id, area_id)
);

-- 5. Quarterly Spotlights (2–3 Priority Areas) & WOOP Themes
CREATE TABLE quarterly_spotlights (
    quarter_label       TEXT NOT NULL,          -- e.g. 'Q1 2027'
    area_id             TEXT NOT NULL REFERENCES life_areas(id),
    PRIMARY KEY (quarter_label, area_id)
);

CREATE TABLE quarterly_goals (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    quarter_label       TEXT NOT NULL,          -- e.g. 'Q1 2027'
    due_date            TEXT,                   -- YYYY-MM-DD
    title               TEXT NOT NULL,          -- e.g. 'Keep small promises'
    obstacle            TEXT NOT NULL DEFAULT '', -- WOOP: primary internal barrier (Oettingen)
    if_then_plan        TEXT NOT NULL DEFAULT '', -- WOOP: "If [trigger], then [action]" (Gollwitzer)
    sort_order          INTEGER NOT NULL DEFAULT 0,
    status              TEXT NOT NULL DEFAULT 'active', -- active | completed | archived
    created_at          TEXT NOT NULL
);

CREATE TABLE quarterly_goal_areas (
    goal_id             INTEGER NOT NULL REFERENCES quarterly_goals(id) ON DELETE CASCADE,
    area_id             TEXT NOT NULL REFERENCES life_areas(id),
    PRIMARY KEY (goal_id, area_id)
);

CREATE TABLE goal_milestones (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    goal_id             INTEGER NOT NULL REFERENCES quarterly_goals(id) ON DELETE CASCADE,
    title               TEXT NOT NULL,
    is_completed        INTEGER NOT NULL DEFAULT 0,
    completed_at        TEXT,
    sort_order          INTEGER NOT NULL DEFAULT 0
);

-- 6. Daily Routines, Daily Planner Tasks & Emergency Reserve Grace Passes
CREATE TABLE routines (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    title               TEXT NOT NULL,
    section             TEXT NOT NULL CHECK (section IN ('morning', 'midday', 'evening')),
    cadence             TEXT NOT NULL DEFAULT 'daily', -- daily | weekdays | weekends | weekly_target | custom
    weekly_target       INTEGER,                       -- e.g. 4 for "4 of 7 days"; NULL for strict daily/weekday
    days_of_week        TEXT NOT NULL DEFAULT '0,1,2,3,4,5,6',
    area_id             TEXT REFERENCES life_areas(id),
    goal_id             INTEGER REFERENCES quarterly_goals(id),
    sort_order          INTEGER NOT NULL DEFAULT 0,
    is_active           INTEGER NOT NULL DEFAULT 1,
    created_at          TEXT NOT NULL
);

CREATE TABLE grace_passes (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    month_key           TEXT NOT NULL,          -- YYYY-MM (enforces monthly_grace_quota)
    applied_date        TEXT NOT NULL,          -- YYYY-MM-DD date protected
    routine_id          INTEGER REFERENCES routines(id) ON DELETE SET NULL, -- NULL = whole-day pass
    note                TEXT NOT NULL DEFAULT '',
    created_at          TEXT NOT NULL
);
CREATE INDEX idx_grace_passes_month ON grace_passes(month_key);

CREATE TABLE daily_tasks (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    task_date           TEXT NOT NULL,          -- YYYY-MM-DD in user local tz
    section             TEXT NOT NULL CHECK (section IN ('today', 'morning', 'midday', 'evening')),
    title               TEXT NOT NULL,
    routine_id          INTEGER REFERENCES routines(id) ON DELETE SET NULL,
    area_id             TEXT REFERENCES life_areas(id),
    goal_id             INTEGER REFERENCES quarterly_goals(id),
    is_completed        INTEGER NOT NULL DEFAULT 0,
    completed_at        TEXT,
    sort_order          INTEGER NOT NULL DEFAULT 0,
    created_at          TEXT NOT NULL
);
CREATE INDEX idx_daily_tasks_date ON daily_tasks(task_date);
CREATE UNIQUE INDEX idx_daily_tasks_routine_once
    ON daily_tasks(task_date, routine_id) WHERE routine_id IS NOT NULL;

-- 7. Check-In Schedules, Coach Conversations & Pending Proposals
CREATE TABLE checkin_schedules (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    kind                TEXT NOT NULL UNIQUE,   -- daily_morning | daily_evening | weekly | monthly
    enabled             INTEGER NOT NULL DEFAULT 1,
    channel             TEXT NOT NULL DEFAULT 'telegram', -- telegram | web | both
    time_local          TEXT NOT NULL,          -- HH:MM
    day_of_week         INTEGER,                -- 0=Mon..6=Sun (weekly)
    day_of_month        INTEGER,                -- 1..28 (monthly)
    last_sent_at        TEXT,
    next_due_at         TEXT
);

CREATE TABLE coach_messages (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    channel             TEXT NOT NULL,          -- web | telegram
    thread_kind         TEXT NOT NULL,          -- onboarding | daily | weekly | monthly | general
    role                TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content             TEXT NOT NULL,
    provider_used       TEXT,
    model_used          TEXT,
    duration_ms         INTEGER,
    created_at          TEXT NOT NULL
);

CREATE TABLE coach_proposals (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    kind                TEXT NOT NULL,          -- onboarding_plan | score_update | goal_update | routine_update
    summary             TEXT NOT NULL,
    payload_json        TEXT NOT NULL,          -- validated Pydantic JSON ready to apply
    status              TEXT NOT NULL DEFAULT 'pending', -- pending | applied | dismissed
    created_at          TEXT NOT NULL,
    resolved_at         TEXT
);

CREATE TABLE brain_usage_log (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    provider            TEXT NOT NULL,
    model               TEXT NOT NULL DEFAULT '',
    purpose             TEXT NOT NULL,          -- onboarding | daily_checkin | weekly_review | chat
    input_tokens        INTEGER,
    output_tokens       INTEGER,
    duration_ms         INTEGER NOT NULL,
    status              TEXT NOT NULL,          -- ok | error | rate_limited
    created_at          TEXT NOT NULL
);
```

---

## 6. Subscription-Backed Brain Engine (Claude, Codex, Gemini + API Fallback)

Yearwheel treats the AI model as a clean, isolated text/JSON reasoning engine. Every provider implements the same `BrainProvider` protocol:

```python
class BrainProvider(Protocol):
    name: str
    def health_check(self) -> ProviderStatus: ...
    async def complete(self, req: BrainRequest) -> BrainResult: ...
```

### 6.1 Local Subscription CLI Adapters (Zero API Bill)
Each CLI adapter runs **strictly isolated** so the user's own coding-agent instructions, MCP servers, shell tools, or project files never bleed into life-coaching prompts—and coaching conversations never pollute the user's coding transcripts:

| Provider | Subscription | Invocation & Isolation Strategy | Preflight Health Check |
|---|---|---|---|
| **Claude CLI** (`claude_cli`) | Claude Pro / Max (`claude login`) | `claude -p --output-format json --safe-mode --setting-sources "" --tools "" --strict-mcp-config --disable-slash-commands --no-session-persistence`, prompt passed via `stdin`, fresh temp `cwd`, strips `CLAUDE*` session env vars. Resolves Windows `.cmd` shims to native `claude.exe`. | Probes `claude --help` for required isolation flags; caches by binary fingerprint. |
| **Codex CLI** (`codex_cli`) | ChatGPT Plus / Pro (`codex login`) | Isolated temp `CODEX_HOME` + empty workspace, read-only/no-tools config lockdown, access-only copy of `~/.codex/auth.json` (refresh token stripped so Yearwheel never mutates native login), strips `OPENAI_API_KEY` so calls never bill per token. | Verifies `codex --version`, valid ChatGPT `auth.json` (not expired), and effective config lockdown. |
| **Gemini CLI** (`gemini_cli`) | Google AI / Gemini CLI OAuth (`gemini`) | Runs `@google/gemini-cli` in headless non-interactive mode (`gemini -p "" --output-format json`) with prompt on `stdin`, isolated temp `cwd`, disabled extensions/MCP/tools via isolated settings override, using the user's existing Gemini CLI OAuth credentials (strips `GEMINI_API_KEY` in subscription mode so it stays on the user's subscription/free quota). | Probes `gemini --version` & `--help` for supported headless flags and confirms active CLI login. |

> **Important design note:** If a CLI is missing, outdated, or logged out, `health_check()` returns a clear, human-friendly status and exact 1-line fix shown directly inside **Dashboard → Settings → AI Coach** (never a raw traceback).

### 6.2 Direct API Key Fallback (Optional & Cloud-Ready)
For users who deploy Yearwheel to Render / Fly.io / Docker (where interactive CLI OAuth isn't practical) or who prefer pay-per-token:
- `anthropic_api` — Messages API via `httpx` (key from Keychain `anthropic_api_key` or `ANTHROPIC_API_KEY`).
- `openai_api` — Responses API via `httpx` (key from Keychain `openai_api_key` or `OPENAI_API_KEY`).
- `gemini_api` — Gemini API via `httpx` (key from Keychain `gemini_api_key` or `GEMINI_API_KEY`).

### 6.3 Deterministic Guardrails
- **Daily Call Cap:** Default `30` coach calls/day (configurable) so runaway loops cannot drain a user's subscription quota.
- **Quiet Hours:** Scheduled check-ins never fire during configured quiet hours (e.g., `22:00–07:00` local time).
- **Structured Proposals:** The coach never mutates Vision, Quarterly Goals, or official Monthly Wheel scores silently. It returns a structured JSON proposal validated by Pydantic; the user clicks **Apply** in the dashboard (or taps **Confirm** in Telegram) to commit atomically.

---

## 7. Telegram Bot & Check-In Scheduler

### 7.1 Zero-Tunnel Telegram Integration
- Uses Telegram Bot API **long polling** (`getUpdates` with `timeout=30`) over outbound HTTPS (`httpx`).
- **No webhooks, no ngrok, no static IP, no domain, no firewall changes.**
- **Guided In-Dashboard Setup (2 minutes):**
  1. Dashboard shows 3 crisp steps: message `@BotFather` → `/newbot` → paste token into the masked **Telegram Bot Token** input.
  2. Yearwheel validates the token via `getMe`, stores it in the **OS Keychain**, and generates a one-time 6-character pairing code (e.g., `/start YW-492K`).
  3. User taps the deep link `https://t.me/<bot_username>?start=YW-492K` on their phone → Yearwheel binds their `chat_id` and rejects messages from any other Telegram user.
- **Two-Tier Action Trust Rule:**
  - *Low-stakes daily updates* (natural-language evening task check-offs, adding a task for today, spending a Grace Pass on explicit request) execute **immediately** via `PlannerService` (using Pydantic-validated structured JSON from the isolated brain) and reply with a concise confirmation + `"undo"` support.
  - *High-stakes plan changes* (1-Year Vision, Quarterly WOOP Themes, official Monthly Wheel snapshots) always create a **Confirmable Proposal** (`[Apply]` / `[Dismiss]`) so the coach never silently rewrites the user's plan.

### 7.2 Laptop-Friendly Catch-Up & Adaptive Anti-Fatigue Scheduler
- Runs inside the FastAPI lifespan loop (checks every 60 seconds, zero LLM cost unless a check-in is due).
- Each schedule stores `next_due_at` and `last_sent_at` in SQLite.
- **Graceful wake behavior:**
  - If a daily morning check-in (`08:00`) was missed while the laptop slept, and the laptop wakes before the catch-up window expires (e.g., within 6 hours, outside quiet hours), Yearwheel sends it once upon waking.
  - Weekly and monthly check-ins have a wider catch-up window (48 hours / 7 days) so a missed weekend never skips a monthly Wheel tick.
  - Stale missed daily prompts older than the catch-up window are skipped cleanly—never creating a backlog flood.
- **Adaptive Anti-Fatigue Cadence (*Deci & Ryan SDT; Epstein et al.; Dai, Milkman & Riis, 2014*):**
  - If the user does not reply to **3 consecutive daily check-ins**, Yearwheel sets `cadence_state = 'downshifted'`, pauses daily pings, and sends one low-pressure autonomy-supportive note (*"Looks like a packed week—pausing daily check-ins so I'm not noise. Reply anytime, or we'll reset cleanly on Monday."*).
  - Automatically schedules a warm **Fresh Start** re-entry message on the next **Monday morning** or **1st of the month**; any user reply or dashboard activity restores normal cadence seamlessly.
  - Evening Telegram check-ins include inline quick-reply buttons (e.g., `[All done]`, `[10-min mini win]`, `[Use Grace Pass (2 left)]`).

### 7.3 Optional Telegram Voice Memos (Spoken Life Coach)
Users can opt into receiving **native Telegram voice-note bubbles** (`sendVoice` with `audio/ogg; codecs=opus`) instead of—or alongside—text messages for morning encouragement, missed-task nudges, weekly reflections, or monthly celebrations.

- **Written for the ear:** When voice mode is enabled, the coach formats a short, natural spoken script (15–40 seconds / ~40–100 words, zero markdown bullets or URLs) tailored to the user's selected `coach_tone` (*Warm Mentor*, *Direct Accountability*, or *Calm Stoic*) and stores the full transcript in `coach_messages` so it remains searchable in the Dashboard.
- **Pluggable TTS Providers (configured in Dashboard → Settings → Telegram & Voice):**
  1. **Local Free TTS (`local_kokoro` — default, $0 API bill, 100% private):** Uses lightweight local neural TTS (Kokoro-ONNX / Piper) encoded to OGG/Opus locally—no cloud voice API required.
  2. **OpenAI TTS (`openai_tts` — optional):** Uses `gpt-4o-mini-tts` with native `response_format="opus"` (no transcoding step needed; reuses Keychain `openai_api_key`).
  3. **ElevenLabs (`elevenlabs` — optional):** Studio-grade lifelike voices via Keychain `elevenlabs_api_key`.
- **Granular Controls:** Users choose `off`, `voice_and_text` (voice note + short text summary), or `voice_only`, and toggle which check-in triggers send audio (e.g., *Morning kickoff*, *Missed-task evening nudge*, *Weekly review*, *Monthly Wheel milestone*).
- **Graceful Fallback:** If TTS synthesis fails or isn't installed, Yearwheel falls back to sending the text message cleanly and surfaces a one-line status hint in Settings—never dropping a check-in.
- **Planned v1.1 Extension (Two-Way Voice):** Reply to your coach by holding the Telegram mic button while walking; Yearwheel transcribes inbound OGG notes locally (e.g., `faster-whisper`) or via Whisper API and checks off tasks / logs reflections automatically.

---

## 8. Local MCP Server & Agent Integration

### 8.1 Architecture (`yearwheel mcp`)
- Built with the official Python `mcp` SDK over `stdio`.
- Communicates with the running local Yearwheel API over `127.0.0.1` using a dedicated **scoped `agent-token`** (`data/agent-token`, `0600`)—never the user's `dashboard-token`.
- Server-side `mcp/policy.py` enforces what external agents can and cannot do:
  - **Allowed:** Read Wheel/Trajectory/Vision/Goals/Today's Planner, log task completion, add a task for today, draft a goal/vision/score proposal for user approval, open the dashboard link.
  - **Blocked (Dashboard-only):** Reading/writing secrets, changing AI provider/Telegram settings, deleting life areas or snapshots, exporting full database dumps without explicit user action.

### 8.2 MCP Tool Surface
| Tool | Access | Purpose |
|---|---|---|
| `get_wheel_overview` | Read | Current 11-area scores, composite `X / 110`, delta from Month 1 baseline |
| `get_trajectory` | Read | Full 12-month score series + per-area trend summary |
| `get_vision_and_goals` | Read | 1-Year Vision statements + active Quarterly Themes & milestone progress |
| `get_today_planner` | Read | Today's tasks grouped by section, streaks, and upcoming 7-day items |
| `complete_task` | Write (safe) | Mark a daily task completed (or uncompleted) |
| `add_today_task` | Write (safe) | Add an item to today's planner or Coming Up |
| `propose_wheel_checkin` | Propose | Submit a draft monthly/weekly score snapshot for user approval in Dashboard |
| `propose_goal_or_vision` | Propose | Draft updates to 1-Year Vision or Quarterly Goals for user confirmation |
| `open_dashboard` | Read | Returns a single-use short-lived handoff link to open the Dashboard |

### 8.3 One-Command Connect (`yearwheel connect`)
- Detects installed **Claude Desktop**, **Claude Code**, **Codex**, and **Antigravity** configurations on macOS, Windows, and Linux.
- Shows exact diff before editing, backs up existing config files, and supports `yearwheel connect --remove`.
- Also available as a 1-click button inside **Dashboard → Settings → Connect Your Agent**.

---

## 9. Security, Privacy & Secret Storage

1. **OS Keychain first (`secrets.py`):**
   - Uses Python `keyring` (macOS Keychain, Windows Credential Manager, Linux Secret Service) under service name `yearwheel`.
   - Fallback to environment variables (`YEARWHEEL_TELEGRAM_TOKEN`, `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`) for headless Docker/Render/Fly.io deployments.
   - `MemorySecretBackend` injected in unit tests so tests never touch the developer's real keychain.
2. **In-Dashboard Secret UI:**
   - Secrets are write-only from the browser: the API only returns `{ configured: true, hint: "…8x2f" }`, never raw secret strings.
   - Users never hand-edit `.env` files.
3. **Loopback & Auth Hardening:**
   - Server binds to `127.0.0.1` by default (never `0.0.0.0` unless explicitly configured for cloud hosting with auth enabled).
   - Auto-generated 256-bit `dashboard-token` (`0600`) passed via URL fragment (`http://127.0.0.1:7420/#token=...`) → exchanged for an `HttpOnly`, `SameSite=Strict` session cookie so tokens don't linger in browser history or logs.
   - Strict `Host` and `Origin` header validation prevents DNS-rebinding and cross-site localhost requests.

---

## 10. Zero-Friction Install, Agent Setup & Optional Cloud Hosting

### 10.1 README Top-of-Page Experience
1. **Path A — "Let Your AI Agent Set It Up" (Primary for non-technical users):**
   A crisp copyable box at the top of `README.md`:
   > Clone this repo, open your AI agent (Claude Code, Codex, Gemini CLI, Antigravity, or Cursor), and paste:  
   > **`Set up Yearwheel for me and open the dashboard.`**
   
   Both `CLAUDE.md` and `AGENTS.md` instruct the agent to:
   - Check Python 3.11+ & create `.venv` / install `yearwheel` via `uv` or `pip`.
   - Check which subscription CLI is already signed in (`claude`, `codex`, or `gemini`).
   - Start `yearwheel start` and hand the user the clickable `localhost` dashboard URL.
   - **Never ask the user to paste secrets into chat**—instead direct them to the Dashboard's **Settings** tab for Telegram setup (optional) and immediately launch the guided onboarding interview.
2. **Path B — One-Command CLI:**
   ```bash
   uv tool install yearwheel   # or: pip install -e .
   yearwheel start             # opens http://127.0.0.1:7420
   ```
3. **Instant Demo Mode (`yearwheel demo`):**
   Boots an isolated in-memory/temp SQLite instance pre-populated with a rich, fictional 6-month journey so anyone evaluating the repo can experience the Wheel, 12-Month Trajectory Graph, Vision, Quarterly Goals, and Daily Planner in 5 seconds before onboarding themselves.

### 10.2 Optional 24/7 Cloud Deployment (`docs/hosting.md`)
- Clear note in README: *"Running locally means check-ins pause when your laptop sleeps and catch up when you wake it. Want 24/7 Telegram check-ins even with your laptop closed? Deploy Yearwheel in 5 minutes using our included `Dockerfile` or `render.yaml` (with a persistent volume for SQLite + an API key)."*

---

## 11. Level-10 Visual Design System

Yearwheel's UI must feel like an **object people are proud to open every morning**—not a generic admin dashboard.

### Non-Negotiable Craft Standards
- **Typography:** Distinct typographic hierarchy pairing expressive display typography with razor-sharp UI sans and tabular numerals (`font-variant-numeric: tabular-nums`) for scores, streaks, and axis ticks.
- **Custom Data Visualizations (Zero clunky chart-library defaults):**
  - Hand-crafted animated SVG **Wheel of Life** with radial gridlines, subtle area fills, ghost comparison overlay, and tactile hover/click scoring.
  - Hand-crafted smooth SVG **12-Month Fulfillment Trajectory (`0 → 110`)** with gradient area fill, interactive monthly nodes, and delta callouts (`+24 pts since Month 1`).
- **Spatial Clarity:** Generous whitespace, deliberate 2-column editorial compositions on desktop that collapse cleanly to mobile / narrow agent side-panels (`360px+`).
- **Tactile Feedback:** Spring-eased checkbox strike-throughs, subtle streak pills, calm transitions—zero flashy gimmicks or AI-slop purple gradients.
- **Full Light & Dark Modes:** Built entirely on semantic CSS variables in `frontend/src/styles/tokens.css`.

### Locked Visual Identity & 4-Screen Architecture
- **Selected Visual Identity:** **Tactile Editorial Journal**
  - **Light ("Alabaster Paper"):** Background `#F6F2E9` (with subtle dot-paper texture), card `#FFFDF8`, secondary `#F8F4EA`, hairline border `#E4DCC9`, ink `#1E1B18`, muted `#676056`, primary Spotlight indigo `#334E88`, terracotta `#C05A3B` (baseline arcs & WOOP obstacles), sage `#2D7856` (positive deltas, streaks & If-Then plans), active-day parchment gold `#F5E8C0`.
  - **Dark ("Evening Study"):** Background `#141210`, card `#1E1B17`, ink `#F2ECE0`, indigo `#86A2E8`, terracotta `#E48564`, sage `#6CC79B`.
  - **Typography:** Editorial display serif (`Iowan Old Style` / `Newsreader` / `Georgia`) for titles and italic personal entries vs. crisp sans for UI controls and tabular monospace numerals for all metrics.
- **Screen Architecture:**
  1. **Wheel of Life (`WheelPage`):** Delta-first Momentum Header (`+X pts since Month 1` + `X / 110`) → **Today's Lever** actionable bridge → 2-column editorial grid (**Interactive 11-Area Wheel** with 2–3 bold Spotlight slices vs. muted Maintain slices + Month 1 baseline ghost arc | **Dual-Mode Right Panel** switching between *Area Deep-Dive* [slider, Vision, WOOP Obstacle/If-Then, linked routines, Spotlight toggle] and *All 11 Visions*) → **12-Month Trajectory (`0–110`)** with clickable monthly reflections + **Habit → Wheel Correlation Chips** → **Q2 Quarterly Themes & WOOP Cards**.
  2. **Daily Planner (`PlannerPage`):** Optional zero-guilt **Fresh Start** card (after 4+ quiet days) → 7-day Week Strip + **Monthly Grace Passes** pill → Lined-paper notebook (`Just for this day`, `Morning`, `Mid-Day`, `Evening`, terracotta left margin rule, Day-7 anchor badge, flexible/weekly streak pills, inline task add) + Right Rail (**Emergency Reserves**, **Coming Up**, **Telegram Coach Pulse**).
  3. **Coach & Accountability (`CoachPage`):** Coach Tone switcher (*Warm Mentor*, *Direct Accountability*, *Calm Stoic*) → **Telegram Voice Memo preview** (waveform + transcript + autonomy-supportive quick replies) + **Structured Proposal Approval Card** (human-in-the-loop gate) + **Shareable Weekly Buddy Card** (local-only, hides private text).
  4. **Settings & Secrets (`SettingsPage`):** Subscription CLI Brain picker (**Claude Code**, **Codex**, **Gemini CLI**) + collapsible Keychain API key fallback → **Telegram & Voice Memos** (OS Keychain masked token, free local Kokoro TTS default + optional OpenAI/ElevenLabs upgrade, adaptive cadence status) → **Connect Your Agent (MCP)** one-click rows.

---

## 12. Code Quality, Testing & Release Bar

### Inline Behavioral Research Attribution Standard
Because engineers and product builders will read this codebase directly, every module implementing a behavioral-science mechanic **must** include a concise `Behavioral Basis:` block in its module/function docstring citing the empirical rationale and pointing to `RESEARCH.md`:
- `planner_service.py`: Flexible streaks & Monthly Grace Passes (*Sharif & Shu, 2017, JMR*; *Silverman & Barasch, 2023, JCR*); Day-7 milestone anchor; Fresh Start re-entry (*Epstein et al.*; *Dai, Milkman & Riis, 2014*).
- `goal_service.py` & `wheel_service.py`: 2–3 Quarterly Spotlight Area focus limit (*Dalton & Spiller, 2012, JCR*); WOOP Obstacle + If-Then fields (*Oettingen & Mayer, 2002*; *Wang et al., 2021*; *Gollwitzer & Sheeran, 2006*).
- `insights_service.py`: Delta-first momentum & deterministic Habit → Wheel cross-domain correlation chips (*ACM CHI Personal Informatics*).
- `scheduler_service.py` & `prompts/coach_system.md`: Adaptive anti-fatigue cadence & autonomy-supportive choice framing (*Deci & Ryan SDT*); Fresh Start Monday/1st landmarks (*Dai, Milkman & Riis, 2014*).
- `buddy_card_service.py`: External weekly progress reporting lift (*Harkin et al., 2016, Psych. Bull.*; *Matthews*).

### Quality, Testing & CI Bar
Because Yearwheel is a flagship open-source release for Quiet Signal Labs:
- **Linting & Static Analysis:** `ruff check`, `ruff format`, `mypy --strict` (Python); `tsc --noEmit`, `eslint` (TypeScript).
- **Test Pyramid (Target: fast, deterministic, zero network calls in CI):**
  - `pytest` covering SQLite migrations, Wheel/Trajectory math, Spotlight limits, WOOP fields, midnight rollover, flexible streaks & Grace Pass quota enforcement, Fresh Start detection, Habit → Wheel correlation math, catch-up + adaptive downshift scheduler windows, CLI isolation flag verification, Telegram `chat_id` pairing security, Keychain secret redaction, and MCP policy enforcement.
  - Frontend component & visual smoke tests (`vitest` + `playwright` screenshots in CI).
- **Zero Real Personal Data:** Strict `CONTRIBUTING.md` + CI hygiene ensuring no real personal entries, tokens, or emails ever appear in commits, fixtures, or screenshots.
- **GitHub Actions CI:** Runs Python tests + type checks + frontend build + bundle check on every PR.

---

## 13. Phased Implementation Plan

| Phase | Milestone | Key Deliverables |
|---|---|---|
| **Phase 0** | **UI Sign-Off & Repo Scaffolding** | Finalize Editorial Journal UI proposal adjustments; lock `tokens.css`; initialize git repo, `pyproject.toml`, Vite/React app, CI workflow, `ruff`/`mypy`. |
| **Phase 1** | **Deterministic Core & Level-10 Dashboard** | SQLite migrations & repositories; 11-area Wheel (with 2–3 Quarterly Spotlights & baseline ghost ring), 12-Month Trajectory + Habit → Wheel Correlation Chips + Today's Lever, 1-Year Vision, Quarterly WOOP Themes (Obstacle + If-Then), Daily Planner + Flexible Streaks + Grace Passes + Fresh Start card + Coming Up; full Light/Dark UI; `yearwheel demo` seed data. |
| **Phase 2** | **Security, Secrets & Brain Engine** | Loopback token auth, OS Keychain (`secrets.py`), in-dashboard Settings & Secrets UI; isolated `claude_cli`, `codex_cli`, `gemini_cli` + direct API key providers; provider health checks & call budget. |
| **Phase 3** | **Agentic Coach, WOOP Onboarding & Buddy Card** | Editable autonomy-supportive Markdown prompts; WOOP Onboarding Interview state machine (web chat); Pydantic proposal validator + Approval Cards; Daily/Weekly/Monthly check-in generators; 1-click local Shareable Weekly Buddy Card. |
| **Phase 4** | **Telegram, Voice Memos & Adaptive Scheduler** | Zero-tunnel long-polling Telegram bot; guided in-dashboard pairing wizard; optional Telegram `sendVoice` audio check-ins (free local Kokoro/Piper default + optional OpenAI/ElevenLabs upgrade); catch-up + adaptive anti-fatigue scheduler with Monday/1st Fresh Start re-entry; inline `[Use Grace Pass]` & natural-language evening task check-offs. |
| **Phase 5** | **MCP Server, Packaging & Open-Source Polish** | `yearwheel mcp` stdio server + scoped `agent-token` policy; `yearwheel connect` auto-config; `CLAUDE.md` & `AGENTS.md` setup guides; `Dockerfile` + `render.yaml` + `docs/`; polished `README.md` with light/dark screenshots and research highlights. |
