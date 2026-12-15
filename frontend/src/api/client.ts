export interface HealthResponse {
  status: string;
  version: string;
  demo_mode: boolean;
}

export interface AreaOverview {
  id: string;
  name: string;
  description: string;
  sort_order: number;
  current_score: number;
  baseline_score: number;
  delta: number;
  is_spotlight: boolean;
  vision: string;
}

export interface TrajectoryTick {
  month_index: number;
  label: string;
  full_label: string;
  year: number;
  snapshot_id: number | null;
  recorded_date: string | null;
  score: number | null;
  reflection_note: string;
  is_current: boolean;
}

export interface WheelOverview {
  challenge_title: string;
  challenge_start: string;
  quarter_label: string;
  current_month_index: number;
  total_score: number;
  baseline_total: number;
  delta_total: number;
  max_possible_score: number;
  spotlight_area_ids: string[];
  areas: AreaOverview[];
  trajectory: TrajectoryTick[];
}

export interface CorrelationChip {
  area_id: string;
  area_name: string;
  tone: "positive" | "accent" | "attention";
  text: string;
}

export interface TodaysLever {
  area_id: string;
  area_name: string;
  area_score: number;
  prompt: string;
  action_title: string;
}

export interface WheelPayload {
  overview: WheelOverview;
  insights: {
    todays_lever: TodaysLever | null;
    correlations: CorrelationChip[];
  };
}

export interface Milestone {
  id: number;
  goal_id: number;
  title: string;
  is_completed: boolean;
  completed_at: string | null;
  sort_order: number;
}

export interface QuarterlyGoal {
  id: number;
  quarter_label: string;
  due_date: string | null;
  title: string;
  obstacle: string;
  if_then_plan: string;
  area_ids: string[];
  area_names: string[];
  completed_count: number;
  total_count: number;
  milestones: Milestone[];
}

export interface TaskItem {
  id: number;
  task_date: string;
  section: "today" | "morning" | "midday" | "evening";
  title: string;
  routine_id: number | null;
  area_id: string | null;
  area_name: string | null;
  is_spotlight: boolean;
  is_completed: boolean;
  streak_days: number;
  weekly_completed: number | null;
  weekly_target: number | null;
  badge_label: string;
}

export interface WeekDaySummary {
  date: string;
  dow: string;
  day_num: number;
  completed: number;
  total: number;
  pct: number;
  is_selected: boolean;
  is_today: boolean;
  has_grace_pass: boolean;
  preview_label: string;
}

export interface ComingUpItem {
  id: number;
  task_date: string;
  section: string;
  title: string;
  days_until: number;
  area_name: string | null;
}

export interface GraceReserveStatus {
  month_key: string;
  quota: number;
  used: number;
  remaining: number;
  protected_today: boolean;
  applied_dates: string[];
}

export interface FreshStartBanner {
  show: boolean;
  days_away: number;
  message: string;
}

export interface PlannerDayView {
  selected_date: string;
  today_date: string;
  weekday_label: string;
  completed_count: number;
  total_count: number;
  completion_pct: number;
  has_seven_day_anchor: boolean;
  top_anchor_streaks: string[];
  week_strip: WeekDaySummary[];
  sections: Record<"today" | "morning" | "midday" | "evening", TaskItem[]>;
  coming_up: ComingUpItem[];
  grace_reserves: GraceReserveStatus;
  fresh_start: FreshStartBanner;
}

export interface ProfileSettings {
  display_name: string;
  timezone: string;
  challenge_title: string;
  challenge_start: string;
  onboarding_status: string;
  theme_mode: string;
  brain_provider:
    | "claude_cli"
    | "codex_cli"
    | "gemini_cli"
    | "anthropic_api"
    | "openai_api"
    | "gemini_api";
  brain_model: string;
  daily_call_cap: number;
  quiet_hours_start: string;
  quiet_hours_end: string;
  telegram_chat_id: string | null;
  coach_tone: "warm_mentor" | "direct_accountability" | "calm_stoic";
  voice_mode: "off" | "voice_and_text" | "voice_only";
  voice_provider: "local_kokoro" | "openai_tts" | "elevenlabs";
  voice_id: string;
  voice_triggers: string[];
  monthly_grace_quota: number;
  cadence_state: string;
  missed_pings_count: number;
  last_active_date: string | null;
}

export interface SecretStatus {
  ref: string;
  configured: boolean;
  source: "keychain" | "env" | "none";
  hint: string;
}

export interface ProviderStatus {
  id: string;
  label: string;
  kind: "subscription_cli" | "api_key";
  available: boolean;
  detail: string;
  setup_hint: string;
  executable: string | null;
}

export interface CheckinSchedule {
  id: number;
  kind: "daily_morning" | "daily_evening" | "weekly" | "monthly";
  enabled: boolean;
  channel: string;
  time_local: string;
  day_of_week: number | null;
  day_of_month: number | null;
  last_sent_at: string | null;
}

export interface PendingPairing {
  code: string;
  bot_username: string;
  deep_link: string;
}

export interface McpClientStatus {
  id: string;
  label: string;
  config_path: string;
  detected: boolean;
  connected: boolean;
}

export interface SettingsPayload {
  profile: ProfileSettings;
  calls_today: number;
  keychain_available: boolean;
  secrets: Record<string, SecretStatus>;
  providers: ProviderStatus[];
  schedules: CheckinSchedule[];
  mcp_clients: McpClientStatus[];
  pending_pairing: PendingPairing | null;
}

export interface BrainTestResult {
  ok: boolean;
  provider?: string;
  model?: string;
  duration_ms?: number;
  reply?: string;
  kind?: string;
  error?: string;
}

export type CoachThreadKind = "coach" | "general" | "onboarding" | "daily" | "weekly" | "monthly";

export interface CoachMessage {
  id: number;
  channel: string;
  thread_kind: string;
  role: "user" | "assistant" | "system";
  content: string;
  provider_used: string | null;
  model_used: string | null;
  duration_ms: number | null;
  created_at: string;
}

export interface CoachProposal {
  id: number;
  kind: "onboarding_plan" | "score_update" | "goal_update" | "routine_update";
  summary: string;
  payload: Record<string, unknown>;
  status: "pending" | "applied" | "dismissed";
  created_at: string;
  resolved_at: string | null;
}

export interface BuddyCard {
  week_label: string;
  month_index: number;
  total_score: number;
  max_possible_score: number;
  delta_total: number;
  weekly_consistency_pct: number;
  spotlights: Array<{ name: string; score: number; delta: number }>;
  share_text: string;
}

export interface CoachStatePayload {
  onboarding_status: string;
  coach_tone: "warm_mentor" | "direct_accountability" | "calm_stoic";
  brain_provider: string;
  messages: CoachMessage[];
  pending_proposals: CoachProposal[];
  recent_proposals: CoachProposal[];
  buddy_card: BuddyCard;
  areas: AreaOverview[];
}

export interface CoachChatResponse {
  user_message: CoachMessage;
  assistant_message: CoachMessage;
  executed: {
    completed_tasks: string[];
    uncompleted_tasks: string[];
    added_tasks: string[];
    grace_pass_applied: boolean;
    applied_proposals?: string[];
    dismissed_proposals?: string[];
  };
  proposal: CoachProposal | null;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
    ...init,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(typeof body.detail === "string" ? body.detail : "Request failed");
  }
  return (await res.json()) as T;
}

export const api = {
  getHealth: () => request<HealthResponse>("/api/health"),
  getWheel: () => request<WheelPayload>("/api/wheel"),
  updateAreaScore: (
    areaId: string,
    score: number,
    kind: "manual" | "pulse" | "monthly" = "manual"
  ) =>
    request<WheelPayload>(`/api/wheel/scores/${encodeURIComponent(areaId)}`, {
      method: "PATCH",
      body: JSON.stringify({ score, kind }),
    }),
  setSpotlights: (areaIds: string[], quarterLabel?: string) =>
    request<WheelPayload>("/api/wheel/spotlights", {
      method: "PUT",
      body: JSON.stringify({ area_ids: areaIds, quarter_label: quarterLabel }),
    }),
  updateVision: (areaId: string, statement: string) =>
    request(`/api/vision/${encodeURIComponent(areaId)}`, {
      method: "PUT",
      body: JSON.stringify({ statement }),
    }),
  getGoals: (quarter?: string) =>
    request<{ goals: QuarterlyGoal[] }>(
      quarter ? `/api/goals?quarter=${encodeURIComponent(quarter)}` : "/api/goals"
    ),
  toggleMilestone: (milestoneId: number, completed: boolean) =>
    request<Milestone>(`/api/milestones/${milestoneId}`, {
      method: "PATCH",
      body: JSON.stringify({ completed }),
    }),
  getPlanner: (dateStr?: string) =>
    request<PlannerDayView>(
      dateStr ? `/api/planner?date_str=${encodeURIComponent(dateStr)}` : "/api/planner"
    ),
  addTask: (payload: {
    title: string;
    task_date?: string;
    section: "today" | "morning" | "midday" | "evening";
    area_id?: string | null;
  }) =>
    request("/api/planner/tasks", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  toggleTask: (taskId: number, completed: boolean) =>
    request(`/api/planner/tasks/${taskId}`, {
      method: "PATCH",
      body: JSON.stringify({ completed }),
    }),
  deleteTask: (taskId: number) =>
    request(`/api/planner/tasks/${taskId}`, { method: "DELETE" }),
  applyGracePass: (appliedDate?: string, note = "") =>
    request<GraceReserveStatus>("/api/planner/grace-pass", {
      method: "POST",
      body: JSON.stringify({ applied_date: appliedDate, note }),
    }),
  ackFreshStart: () =>
    request("/api/planner/fresh-start/ack", { method: "POST" }),
  exchangeSession: (token: string) =>
    request<{ authenticated: boolean }>("/api/auth/session", {
      method: "POST",
      body: JSON.stringify({ token }),
    }),
  getSettings: () => request<SettingsPayload>("/api/settings"),
  updateSettings: (updates: Partial<ProfileSettings>) =>
    request<SettingsPayload>("/api/settings", {
      method: "PATCH",
      body: JSON.stringify(updates),
    }),
  saveSecret: (ref: string, value: string) =>
    request<{ secret: SecretStatus; providers: ProviderStatus[] }>(
      `/api/settings/secrets/${encodeURIComponent(ref)}`,
      {
        method: "PUT",
        body: JSON.stringify({ value }),
      }
    ),
  deleteSecret: (ref: string) =>
    request<{ secret: SecretStatus; providers: ProviderStatus[] }>(
      `/api/settings/secrets/${encodeURIComponent(ref)}`,
      { method: "DELETE" }
    ),
  testBrain: (provider?: string) =>
    request<BrainTestResult>("/api/settings/brain/test", {
      method: "POST",
      body: JSON.stringify({ provider: provider ?? null }),
    }),
  getCoachState: () => request<CoachStatePayload>("/api/coach/state"),
  sendCoachMessage: (message: string, threadKind: CoachThreadKind = "coach") =>
    request<CoachChatResponse>("/api/coach/chat", {
      method: "POST",
      body: JSON.stringify({ message, thread_kind: threadKind }),
    }),
  getBuddyCard: () => request<BuddyCard>("/api/coach/buddy-card"),
  applyProposal: (proposalId: number) =>
    request<{ proposal: CoachProposal }>(`/api/coach/proposals/${proposalId}/apply`, {
      method: "POST",
    }),
  dismissProposal: (proposalId: number) =>
    request<{ proposal: CoachProposal }>(`/api/coach/proposals/${proposalId}/dismiss`, {
      method: "POST",
    }),
  startTelegramPairing: () =>
    request<PendingPairing>("/api/settings/telegram/pair", { method: "POST" }),
  unpairTelegram: () =>
    request<{ paired: boolean }>("/api/settings/telegram/unpair", { method: "POST" }),
  sendTelegramTest: () =>
    request<{ ok: boolean; delivery_mode: string }>("/api/settings/telegram/test", {
      method: "POST",
    }),
  updateSchedule: (
    kind: string,
    payload: { enabled?: boolean; time_local?: string; day_of_week?: number; day_of_month?: number }
  ) =>
    request<CheckinSchedule>(`/api/settings/schedules/${encodeURIComponent(kind)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  connectMcpClient: (clientId: string) =>
    request<{ client: McpClientStatus }>(
      `/api/settings/mcp/connect/${encodeURIComponent(clientId)}`,
      { method: "POST" }
    ),
  disconnectMcpClient: (clientId: string) =>
    request<{ client: McpClientStatus }>(
      `/api/settings/mcp/connect/${encodeURIComponent(clientId)}`,
      { method: "DELETE" }
    ),
};
