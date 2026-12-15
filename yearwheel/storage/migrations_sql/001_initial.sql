-- Yearwheel initial SQLite schema (001_initial.sql)
-- Privacy invariant: NO secrets or API keys are ever stored in SQLite.

-- 1. Challenge & User Profile (single-user local app, row id = 1)
CREATE TABLE IF NOT EXISTS profile (
    id                  INTEGER PRIMARY KEY CHECK (id = 1),
    display_name        TEXT NOT NULL DEFAULT '',
    timezone            TEXT NOT NULL DEFAULT 'UTC',
    challenge_title     TEXT NOT NULL DEFAULT 'My 1-Year Challenge',
    challenge_start     TEXT NOT NULL,
    onboarding_status   TEXT NOT NULL DEFAULT 'not_started',
    theme_mode          TEXT NOT NULL DEFAULT 'light',
    brain_provider      TEXT NOT NULL DEFAULT 'claude_cli',
    brain_model         TEXT NOT NULL DEFAULT '',
    daily_call_cap      INTEGER NOT NULL DEFAULT 30,
    quiet_hours_start   TEXT NOT NULL DEFAULT '22:00',
    quiet_hours_end     TEXT NOT NULL DEFAULT '07:00',
    telegram_chat_id    TEXT,
    coach_tone          TEXT NOT NULL DEFAULT 'warm_mentor',
    voice_mode          TEXT NOT NULL DEFAULT 'off',
    voice_provider      TEXT NOT NULL DEFAULT 'local_kokoro',
    voice_id            TEXT NOT NULL DEFAULT '',
    voice_triggers_json TEXT NOT NULL DEFAULT '["daily_morning","daily_evening","weekly","monthly"]',
    monthly_grace_quota INTEGER NOT NULL DEFAULT 2,
    cadence_state       TEXT NOT NULL DEFAULT 'normal',
    missed_pings_count  INTEGER NOT NULL DEFAULT 0,
    last_active_date    TEXT,
    created_at          TEXT NOT NULL,
    updated_at          TEXT NOT NULL
);

-- 2. Customizable Wheel of Life Areas (seeded with 11 defaults)
CREATE TABLE IF NOT EXISTS life_areas (
    id                  TEXT PRIMARY KEY,
    name                TEXT NOT NULL,
    description         TEXT NOT NULL DEFAULT '',
    color_token         TEXT NOT NULL DEFAULT 'accent',
    sort_order          INTEGER NOT NULL,
    is_archived         INTEGER NOT NULL DEFAULT 0,
    created_at          TEXT NOT NULL
);

-- 3. 1-Year Vision per Life Area (versioned)
CREATE TABLE IF NOT EXISTS vision_entries (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    area_id             TEXT NOT NULL REFERENCES life_areas(id),
    challenge_year      INTEGER NOT NULL,
    statement           TEXT NOT NULL,
    is_current          INTEGER NOT NULL DEFAULT 1,
    created_at          TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_vision_area_current
    ON vision_entries(area_id, is_current);

-- 4. Wheel of Life Snapshots (baseline, monthly official ticks, weekly, manual)
CREATE TABLE IF NOT EXISTS wheel_snapshots (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    recorded_date       TEXT NOT NULL,
    month_index         INTEGER,
    kind                TEXT NOT NULL,
    total_score         REAL NOT NULL,
    max_possible_score  REAL NOT NULL,
    reflection_note     TEXT NOT NULL DEFAULT '',
    created_at          TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_snapshots_date ON wheel_snapshots(recorded_date);

CREATE TABLE IF NOT EXISTS wheel_snapshot_scores (
    snapshot_id         INTEGER NOT NULL REFERENCES wheel_snapshots(id) ON DELETE CASCADE,
    area_id             TEXT NOT NULL REFERENCES life_areas(id),
    score               REAL NOT NULL CHECK (score >= 0.0 AND score <= 10.0),
    note                TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (snapshot_id, area_id)
);

-- 5. Quarterly Spotlights (2-3 Priority Areas) & WOOP Themes
CREATE TABLE IF NOT EXISTS quarterly_spotlights (
    quarter_label       TEXT NOT NULL,
    area_id             TEXT NOT NULL REFERENCES life_areas(id),
    PRIMARY KEY (quarter_label, area_id)
);

CREATE TABLE IF NOT EXISTS quarterly_goals (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    quarter_label       TEXT NOT NULL,
    due_date            TEXT,
    title               TEXT NOT NULL,
    obstacle            TEXT NOT NULL DEFAULT '',
    if_then_plan        TEXT NOT NULL DEFAULT '',
    sort_order          INTEGER NOT NULL DEFAULT 0,
    status              TEXT NOT NULL DEFAULT 'active',
    created_at          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS quarterly_goal_areas (
    goal_id             INTEGER NOT NULL REFERENCES quarterly_goals(id) ON DELETE CASCADE,
    area_id             TEXT NOT NULL REFERENCES life_areas(id),
    PRIMARY KEY (goal_id, area_id)
);

CREATE TABLE IF NOT EXISTS goal_milestones (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    goal_id             INTEGER NOT NULL REFERENCES quarterly_goals(id) ON DELETE CASCADE,
    title               TEXT NOT NULL,
    is_completed        INTEGER NOT NULL DEFAULT 0,
    completed_at        TEXT,
    sort_order          INTEGER NOT NULL DEFAULT 0
);

-- 6. Daily Routines, Daily Planner Tasks & Monthly Grace Passes
CREATE TABLE IF NOT EXISTS routines (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    title               TEXT NOT NULL,
    section             TEXT NOT NULL CHECK (section IN ('morning', 'midday', 'evening')),
    cadence             TEXT NOT NULL DEFAULT 'daily',
    weekly_target       INTEGER,
    days_of_week        TEXT NOT NULL DEFAULT '0,1,2,3,4,5,6',
    area_id             TEXT REFERENCES life_areas(id),
    goal_id             INTEGER REFERENCES quarterly_goals(id) ON DELETE SET NULL,
    sort_order          INTEGER NOT NULL DEFAULT 0,
    is_active           INTEGER NOT NULL DEFAULT 1,
    created_at          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_tasks (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    task_date           TEXT NOT NULL,
    section             TEXT NOT NULL CHECK (section IN ('today', 'morning', 'midday', 'evening')),
    title               TEXT NOT NULL,
    routine_id          INTEGER REFERENCES routines(id) ON DELETE SET NULL,
    area_id             TEXT REFERENCES life_areas(id),
    goal_id             INTEGER REFERENCES quarterly_goals(id) ON DELETE SET NULL,
    is_completed        INTEGER NOT NULL DEFAULT 0,
    completed_at        TEXT,
    sort_order          INTEGER NOT NULL DEFAULT 0,
    created_at          TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_daily_tasks_date ON daily_tasks(task_date);
CREATE UNIQUE INDEX IF NOT EXISTS idx_daily_tasks_routine_once
    ON daily_tasks(task_date, routine_id) WHERE routine_id IS NOT NULL;

CREATE TABLE IF NOT EXISTS grace_passes (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    month_key           TEXT NOT NULL,
    applied_date        TEXT NOT NULL,
    routine_id          INTEGER REFERENCES routines(id) ON DELETE SET NULL,
    note                TEXT NOT NULL DEFAULT '',
    created_at          TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_grace_passes_month ON grace_passes(month_key);
CREATE INDEX IF NOT EXISTS idx_grace_passes_date ON grace_passes(applied_date);

-- 7. Check-In Schedules, Coach Conversations, Proposals & Usage Telemetry
CREATE TABLE IF NOT EXISTS checkin_schedules (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    kind                TEXT NOT NULL UNIQUE,
    enabled             INTEGER NOT NULL DEFAULT 1,
    channel             TEXT NOT NULL DEFAULT 'telegram',
    time_local          TEXT NOT NULL,
    day_of_week         INTEGER,
    day_of_month        INTEGER,
    last_sent_at        TEXT,
    next_due_at         TEXT
);

CREATE TABLE IF NOT EXISTS coach_messages (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    channel             TEXT NOT NULL,
    thread_kind         TEXT NOT NULL,
    role                TEXT NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content             TEXT NOT NULL,
    provider_used       TEXT,
    model_used          TEXT,
    duration_ms         INTEGER,
    created_at          TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS coach_proposals (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    kind                TEXT NOT NULL,
    summary             TEXT NOT NULL,
    payload_json        TEXT NOT NULL,
    status              TEXT NOT NULL DEFAULT 'pending',
    created_at          TEXT NOT NULL,
    resolved_at         TEXT
);

CREATE TABLE IF NOT EXISTS brain_usage_log (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    provider            TEXT NOT NULL,
    model               TEXT NOT NULL DEFAULT '',
    purpose             TEXT NOT NULL,
    input_tokens        INTEGER,
    output_tokens       INTEGER,
    duration_ms         INTEGER NOT NULL,
    status              TEXT NOT NULL,
    created_at          TEXT NOT NULL
);
