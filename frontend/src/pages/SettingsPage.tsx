import { useEffect, useState } from "react";
import { Check, ExternalLink, KeyRound, Play, Send, Shield, Trash2, Volume2 } from "lucide-react";
import {
  api,
  type BrainTestResult,
  type PendingPairing,
  type ProfileSettings,
  type SecretStatus,
  type SettingsPayload,
} from "../api/client";

const SCHEDULE_LABELS: Record<string, string> = {
  daily_morning: "Daily Morning Kickoff",
  daily_evening: "Daily Evening Pulse",
  weekly: "Weekly Review (Sun)",
  monthly: "Monthly Wheel Re-Score (1st)",
};

function SecretField({
  label,
  secretRef,
  status,
  placeholder,
  onSave,
  onClear,
}: {
  label: string;
  secretRef: string;
  status: SecretStatus;
  placeholder: string;
  onSave: (ref: string, value: string) => Promise<void>;
  onClear: (ref: string) => Promise<void>;
}) {
  const [draft, setDraft] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit() {
    if (!draft.trim()) return;
    setBusy(true);
    try {
      await onSave(secretRef, draft.trim());
      setDraft("");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-xs">
        <label className="font-semibold">{label}</label>
        <span
          className="text-[11px] font-medium px-2 py-0.5 rounded-full yw-tabular"
          style={{
            background: status.configured ? "var(--yw-sage-soft)" : "var(--yw-surface-2)",
            color: status.configured ? "var(--yw-sage)" : "var(--yw-ink-faint)",
          }}
        >
          {status.configured ? `${status.source} · ${status.hint}` : "Not set"}
        </span>
      </div>
      <div className="flex items-center gap-2">
        <input
          type="password"
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          placeholder={status.configured ? `Saved (${status.hint}) — enter new value to replace` : placeholder}
          className="flex-1 px-3 py-2 rounded-xl text-xs yw-mono outline-none"
          style={{
            background: "var(--yw-surface-2)",
            border: "1px solid var(--yw-border)",
            color: "var(--yw-ink)",
          }}
        />
        <button
          type="button"
          disabled={busy || !draft.trim()}
          onClick={() => void submit()}
          className="px-3.5 py-2 rounded-xl text-xs font-semibold cursor-pointer disabled:opacity-45"
          style={{ background: "var(--yw-accent)", color: "#FFFDF8" }}
        >
          Save
        </button>
        {status.configured && status.source === "keychain" && (
          <button
            type="button"
            onClick={() => void onClear(secretRef)}
            title="Remove from OS Keychain"
            className="p-2 rounded-xl cursor-pointer"
            style={{
              background: "var(--yw-surface-2)",
              border: "1px solid var(--yw-border)",
              color: "var(--yw-ink-muted)",
            }}
          >
            <Trash2 className="w-3.5 h-3.5" />
          </button>
        )}
      </div>
    </div>
  );
}

export function SettingsPage() {
  const [data, setData] = useState<SettingsPayload | null>(null);
  const [testing, setTesting] = useState(false);
  const [testResult, setTestResult] = useState<BrainTestResult | null>(null);
  const [pairing, setPairing] = useState<PendingPairing | null>(null);
  const [tgBusy, setTgBusy] = useState(false);
  const [tgNotice, setTgNotice] = useState<string | null>(null);
  const [savedNotice, setSavedNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function load() {
    try {
      const res = await api.getSettings();
      setData(res);
      setPairing(res.pending_pairing);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load settings");
    }
  }

  useEffect(() => {
    void load();
  }, []);

  async function patchProfile(updates: Partial<ProfileSettings>) {
    try {
      const updated = await api.updateSettings(updates);
      setData(updated);
      setSavedNotice("Settings saved");
      window.setTimeout(() => setSavedNotice(null), 1800);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save settings");
    }
  }

  async function handleSaveSecret(ref: string, value: string) {
    try {
      await api.saveSecret(ref, value);
      await load();
      setSavedNotice("Stored securely in OS Keychain");
      window.setTimeout(() => setSavedNotice(null), 2200);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save secret");
    }
  }

  async function handleClearSecret(ref: string) {
    try {
      await api.deleteSecret(ref);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to remove secret");
    }
  }

  async function handleTestBrain() {
    if (!data) return;
    setTesting(true);
    setTestResult(null);
    try {
      const res = await api.testBrain(data.profile.brain_provider);
      setTestResult(res);
      await load();
    } catch (err) {
      setTestResult({
        ok: false,
        error: err instanceof Error ? err.message : "Test call failed",
      });
    } finally {
      setTesting(false);
    }
  }

  async function handleStartPairing() {
    setTgBusy(true);
    setTgNotice(null);
    try {
      const p = await api.startTelegramPairing();
      setPairing(p);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start Telegram pairing");
    } finally {
      setTgBusy(false);
    }
  }

  async function handleUnpair() {
    setTgBusy(true);
    try {
      await api.unpairTelegram();
      setPairing(null);
      await load();
    } finally {
      setTgBusy(false);
    }
  }

  async function handleTelegramTest() {
    setTgBusy(true);
    setTgNotice(null);
    try {
      const res = await api.sendTelegramTest();
      setTgNotice(
        res.ok
          ? `✓ Sent test check-in via Telegram (${res.delivery_mode}).`
          : "Telegram send failed — check your token and pairing."
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Telegram test failed");
    } finally {
      setTgBusy(false);
    }
  }

  async function handleScheduleChange(kind: string, updates: { enabled?: boolean; time_local?: string }) {
    try {
      await api.updateSchedule(kind, updates);
      await load();
      setSavedNotice("Schedule updated");
      window.setTimeout(() => setSavedNotice(null), 1600);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update schedule");
    }
  }

  async function handleToggleMcp(clientId: string, currentlyConnected: boolean) {
    try {
      if (currentlyConnected) {
        await api.disconnectMcpClient(clientId);
        setSavedNotice("Disconnected MCP client");
      } else {
        await api.connectMcpClient(clientId);
        setSavedNotice("Connected Yearwheel MCP (restart client to load)");
      }
      window.setTimeout(() => setSavedNotice(null), 2600);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update MCP config");
    }
  }

  if (error) {
    return (
      <div className="yw-card p-6 text-sm" style={{ color: "var(--yw-terracotta)" }}>
        {error}
      </div>
    );
  }
  if (!data) {
    return (
      <div className="yw-card p-8 text-sm" style={{ color: "var(--yw-ink-muted)" }}>
        Loading settings &amp; Keychain status…
      </div>
    );
  }

  const { profile, providers, secrets } = data;
  const cliProviders = providers.filter((p) => p.kind === "subscription_cli");
  const apiProviders = providers.filter((p) => p.kind === "api_key");

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div
            className="text-xs uppercase tracking-widest font-medium mb-1"
            style={{ color: "var(--yw-ink-muted)" }}
          >
            Zero .env Files · OS Keychain Backed
          </div>
          <h1 className="yw-serif text-3xl sm:text-4xl font-semibold leading-tight">
            Settings &amp; Secrets
          </h1>
        </div>
        <div className="flex items-center gap-2 text-xs">
          {savedNotice && (
            <span
              className="px-3 py-1.5 rounded-full font-semibold inline-flex items-center gap-1"
              style={{ background: "var(--yw-sage-soft)", color: "var(--yw-sage)" }}
            >
              <Check className="w-3.5 h-3.5" /> {savedNotice}
            </span>
          )}
          <span
            className="px-3 py-1.5 rounded-full font-medium inline-flex items-center gap-1.5"
            style={{ background: "var(--yw-surface)", border: "1px solid var(--yw-border)" }}
          >
            <Shield className="w-3.5 h-3.5" style={{ color: "var(--yw-sage)" }} />
            {data.keychain_available ? "OS Keychain Active" : "Env Fallback Mode"}
          </span>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Left Column: AI Coach Brain (Subscription CLIs + Optional API Fallback) */}
        <div className="lg:col-span-6 space-y-5">
          <div className="yw-card p-5 sm:p-6 space-y-4">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="yw-serif text-2xl font-semibold">AI Coach Brain</h2>
                <p className="text-xs mt-0.5" style={{ color: "var(--yw-ink-muted)" }}>
                  Runs isolated on your existing Claude, ChatGPT, or Gemini subscription ($0 extra
                  API bill).
                </p>
              </div>
              <span
                className="text-[11px] font-semibold yw-tabular px-2.5 py-1 rounded-full shrink-0"
                style={{ background: "var(--yw-surface-2)", color: "var(--yw-ink-muted)" }}
              >
                {data.calls_today} / {profile.daily_call_cap} calls today
              </span>
            </div>

            {/* Subscription CLIs */}
            <div className="space-y-2">
              {cliProviders.map((p) => {
                const selected = profile.brain_provider === p.id;
                return (
                  <button
                    key={p.id}
                    type="button"
                    onClick={() =>
                      void patchProfile({
                        brain_provider: p.id as ProfileSettings["brain_provider"],
                      })
                    }
                    className="w-full text-left yw-card-soft p-3.5 flex items-start justify-between gap-3 cursor-pointer transition"
                    style={{
                      borderColor: selected ? "var(--yw-accent)" : "var(--yw-border)",
                      background: selected ? "var(--yw-surface)" : "var(--yw-surface-2)",
                    }}
                  >
                    <div className="space-y-0.5 min-w-0">
                      <div className="text-sm font-semibold">{p.label}</div>
                      <div
                        className="text-xs"
                        style={{
                          color: p.available ? "var(--yw-sage)" : "var(--yw-ink-muted)",
                        }}
                      >
                        {p.available ? `✓ ${p.detail}` : p.detail}
                      </div>
                      {!p.available && p.setup_hint && (
                        <div className="text-[11px]" style={{ color: "var(--yw-ink-faint)" }}>
                          {p.setup_hint}
                        </div>
                      )}
                    </div>
                    <span
                      className="text-[11px] font-semibold px-2.5 py-0.5 rounded-full shrink-0"
                      style={{
                        background: selected ? "var(--yw-accent-soft)" : "transparent",
                        color: selected ? "var(--yw-accent)" : "var(--yw-ink-faint)",
                      }}
                    >
                      {selected ? "Active" : p.available ? "Ready" : "Setup"}
                    </span>
                  </button>
                );
              })}
            </div>

            {/* Live Brain Connection Test */}
            <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
              <button
                type="button"
                disabled={testing}
                onClick={() => void handleTestBrain()}
                className="px-4 py-2 rounded-full text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer disabled:opacity-50"
                style={{ background: "var(--yw-accent)", color: "#FFFDF8" }}
              >
                <Play className="w-3.5 h-3.5" />
                {testing ? "Testing isolated call…" : "Test Active Brain"}
              </button>
              <span className="text-[11px]" style={{ color: "var(--yw-ink-faint)" }}>
                Isolated · zero shell tools · zero transcript leakage
              </span>
            </div>

            {testResult && (
              <div
                className="p-3.5 rounded-xl text-xs space-y-1"
                style={{
                  background: testResult.ok ? "var(--yw-sage-soft)" : "var(--yw-terracotta-soft)",
                  color: testResult.ok ? "var(--yw-sage)" : "var(--yw-terracotta)",
                }}
              >
                {testResult.ok ? (
                  <>
                    <div className="font-semibold">
                      ✓ Connected ({testResult.provider} · {testResult.duration_ms}ms)
                    </div>
                    <div className="yw-personal text-sm" style={{ color: "var(--yw-ink)" }}>
                      &ldquo;{testResult.reply}&rdquo;
                    </div>
                  </>
                ) : (
                  <div>{testResult.error}</div>
                )}
              </div>
            )}

            {/* Optional Direct API Key Fallback */}
            <details className="yw-card-soft p-4 space-y-3">
              <summary
                className="text-xs font-semibold cursor-pointer flex items-center gap-1.5"
                style={{ color: "var(--yw-ink-muted)" }}
              >
                <KeyRound className="w-3.5 h-3.5" />
                Optional: Direct API Key Fallback (for Render / Fly.io / Docker)
              </summary>
              <div className="pt-3 space-y-4">
                <div className="flex flex-wrap gap-1.5">
                  {apiProviders.map((p) => {
                    const active = profile.brain_provider === p.id;
                    return (
                      <button
                        key={p.id}
                        type="button"
                        onClick={() =>
                          void patchProfile({
                            brain_provider: p.id as ProfileSettings["brain_provider"],
                          })
                        }
                        className="px-3 py-1 rounded-full text-xs font-medium cursor-pointer"
                        style={{
                          background: active ? "var(--yw-accent)" : "var(--yw-surface)",
                          color: active ? "#FFFDF8" : "var(--yw-ink-muted)",
                          border: "1px solid var(--yw-border)",
                        }}
                      >
                        {p.label.replace(" (API Key)", "")}
                      </button>
                    );
                  })}
                </div>
                <SecretField
                  label="Anthropic API Key"
                  secretRef="anthropic_api_key"
                  status={secrets.anthropic_api_key}
                  placeholder="sk-ant-..."
                  onSave={handleSaveSecret}
                  onClear={handleClearSecret}
                />
                <SecretField
                  label="OpenAI API Key"
                  secretRef="openai_api_key"
                  status={secrets.openai_api_key}
                  placeholder="sk-..."
                  onSave={handleSaveSecret}
                  onClear={handleClearSecret}
                />
                <SecretField
                  label="Google Gemini API Key"
                  secretRef="gemini_api_key"
                  status={secrets.gemini_api_key}
                  placeholder="AIza..."
                  onSave={handleSaveSecret}
                  onClear={handleClearSecret}
                />
              </div>
            </details>
          </div>
        </div>

        {/* Right Column: Telegram Secrets, Voice Memos & Behavioral Guardrails */}
        <div className="lg:col-span-6 space-y-5">
          <div className="yw-card p-5 sm:p-6 space-y-4">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h2 className="yw-serif text-2xl font-semibold">Telegram &amp; Voice Memos</h2>
                <p className="text-xs mt-0.5" style={{ color: "var(--yw-ink-muted)" }}>
                  Free local neural TTS by default; upgrade to OpenAI or ElevenLabs anytime.
                </p>
              </div>
              <Volume2 className="w-4 h-4 shrink-0 mt-1" style={{ color: "var(--yw-accent)" }} />
            </div>

            <SecretField
              label="Telegram BotFather Token"
              secretRef="telegram_bot_token"
              status={secrets.telegram_bot_token}
              placeholder="123456789:AAH..."
              onSave={handleSaveSecret}
              onClear={handleClearSecret}
            />

            {/* Guided 2-Minute Telegram Pairing */}
            <div className="yw-card-soft p-3.5 space-y-2.5 text-xs">
              <div className="flex items-center justify-between gap-2">
                <span className="font-semibold">Telegram Pairing (Zero Webhooks)</span>
                <span
                  className="text-[11px] font-semibold px-2 py-0.5 rounded-full"
                  style={{
                    background: profile.telegram_chat_id
                      ? "var(--yw-sage-soft)"
                      : "var(--yw-surface)",
                    color: profile.telegram_chat_id ? "var(--yw-sage)" : "var(--yw-ink-faint)",
                  }}
                >
                  {profile.telegram_chat_id ? "Paired" : "Not paired"}
                </span>
              </div>

              {profile.telegram_chat_id ? (
                <div className="flex flex-wrap items-center gap-2">
                  <button
                    type="button"
                    disabled={tgBusy}
                    onClick={() => void handleTelegramTest()}
                    className="px-3.5 py-1.5 rounded-full font-semibold inline-flex items-center gap-1.5 cursor-pointer"
                    style={{ background: "var(--yw-accent)", color: "#FFFDF8" }}
                  >
                    <Send className="w-3 h-3" /> Send Test Check-In
                  </button>
                  <button
                    type="button"
                    disabled={tgBusy}
                    onClick={() => void handleUnpair()}
                    className="px-3 py-1.5 rounded-full cursor-pointer"
                    style={{
                      background: "var(--yw-surface)",
                      border: "1px solid var(--yw-border)",
                      color: "var(--yw-ink-muted)",
                    }}
                  >
                    Unpair
                  </button>
                </div>
              ) : (
                <div className="space-y-2">
                  <p style={{ color: "var(--yw-ink-muted)" }} className="leading-snug">
                    1) Create a bot with <strong>@BotFather</strong> and paste its token above. 2)
                    Click below to generate a one-time link and tap <strong>Start</strong> in
                    Telegram.
                  </p>
                  <button
                    type="button"
                    disabled={tgBusy || !secrets.telegram_bot_token.configured}
                    onClick={() => void handleStartPairing()}
                    className="px-3.5 py-1.5 rounded-full font-semibold cursor-pointer disabled:opacity-45"
                    style={{ background: "var(--yw-accent)", color: "#FFFDF8" }}
                  >
                    Generate Pairing Link
                  </button>
                  {pairing && (
                    <div
                      className="p-3 rounded-xl space-y-1.5"
                      style={{
                        background: "var(--yw-surface)",
                        border: "1px solid var(--yw-border-strong)",
                      }}
                    >
                      <div>
                        Send <code className="yw-mono font-semibold">/start {pairing.code}</code> to{" "}
                        <strong>@{pairing.bot_username}</strong>:
                      </div>
                      <a
                        href={pairing.deep_link}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 font-semibold underline"
                        style={{ color: "var(--yw-accent)" }}
                      >
                        Open Telegram Pairing Link <ExternalLink className="w-3 h-3" />
                      </a>
                    </div>
                  )}
                </div>
              )}

              {tgNotice && (
                <div className="font-medium" style={{ color: "var(--yw-sage)" }}>
                  {tgNotice}
                </div>
              )}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 pt-1 text-xs">
              <div className="space-y-1">
                <label className="font-semibold block">Coach Tone</label>
                <select
                  value={profile.coach_tone}
                  onChange={(e) =>
                    void patchProfile({
                      coach_tone: e.target.value as ProfileSettings["coach_tone"],
                    })
                  }
                  className="w-full px-3 py-2 rounded-xl"
                  style={{
                    background: "var(--yw-surface-2)",
                    border: "1px solid var(--yw-border)",
                    color: "var(--yw-ink)",
                  }}
                >
                  <option value="warm_mentor">Warm Mentor</option>
                  <option value="direct_accountability">Direct Accountability</option>
                  <option value="calm_stoic">Calm Stoic</option>
                </select>
              </div>

              <div className="space-y-1">
                <label className="font-semibold block">Voice Memo Delivery</label>
                <select
                  value={profile.voice_mode}
                  onChange={(e) =>
                    void patchProfile({
                      voice_mode: e.target.value as ProfileSettings["voice_mode"],
                    })
                  }
                  className="w-full px-3 py-2 rounded-xl"
                  style={{
                    background: "var(--yw-surface-2)",
                    border: "1px solid var(--yw-border)",
                    color: "var(--yw-ink)",
                  }}
                >
                  <option value="off">Off (Text only)</option>
                  <option value="voice_and_text">Voice Memo + Text Summary</option>
                  <option value="voice_only">Voice Memo Only</option>
                </select>
              </div>

              <div className="space-y-1 sm:col-span-2">
                <label className="font-semibold block">TTS Voice Engine</label>
                <select
                  value={profile.voice_provider}
                  onChange={(e) =>
                    void patchProfile({
                      voice_provider: e.target.value as ProfileSettings["voice_provider"],
                    })
                  }
                  className="w-full px-3 py-2 rounded-xl"
                  style={{
                    background: "var(--yw-surface-2)",
                    border: "1px solid var(--yw-border)",
                    color: "var(--yw-ink)",
                  }}
                >
                  <option value="local_kokoro">Free Local Neural TTS (Kokoro / Piper · $0)</option>
                  <option value="openai_tts">Upgrade: OpenAI TTS (uses OpenAI API Key)</option>
                  <option value="elevenlabs">Upgrade: ElevenLabs (studio voices)</option>
                </select>
              </div>
            </div>

            {profile.voice_provider === "elevenlabs" && (
              <SecretField
                label="ElevenLabs API Key (Optional Upgrade)"
                secretRef="elevenlabs_api_key"
                status={secrets.elevenlabs_api_key}
                placeholder="sk_..."
                onSave={handleSaveSecret}
                onClear={handleClearSecret}
              />
            )}
          </div>

          {/* Check-In Schedule & Behavioral Guardrails Card */}
          <div className="yw-card p-5 sm:p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="yw-serif text-xl font-semibold">Check-In Rhythm &amp; Guardrails</h3>
              <span
                className="text-[11px] font-medium px-2.5 py-0.5 rounded-full"
                style={{ background: "var(--yw-surface-2)", color: "var(--yw-ink-muted)" }}
              >
                Cadence: {profile.cadence_state}
              </span>
            </div>

            <div className="space-y-2 text-xs">
              {data.schedules.map((s) => (
                <div
                  key={s.kind}
                  className="yw-card-soft px-3.5 py-2.5 flex items-center justify-between gap-3"
                >
                  <label className="flex items-center gap-2.5 cursor-pointer select-none">
                    <input
                      type="checkbox"
                      checked={s.enabled}
                      onChange={(e) =>
                        void handleScheduleChange(s.kind, { enabled: e.target.checked })
                      }
                      style={{ accentColor: "var(--yw-accent)" }}
                    />
                    <span className="font-medium">{SCHEDULE_LABELS[s.kind] ?? s.kind}</span>
                  </label>
                  <input
                    type="time"
                    value={s.time_local}
                    onChange={(e) =>
                      void handleScheduleChange(s.kind, { time_local: e.target.value })
                    }
                    className="px-2.5 py-1 rounded-lg yw-tabular text-xs"
                    style={{
                      background: "var(--yw-surface)",
                      border: "1px solid var(--yw-border)",
                      color: "var(--yw-ink)",
                    }}
                  />
                </div>
              ))}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 text-xs pt-1">
              <div className="space-y-1">
                <label className="font-semibold block">Grace Passes / Mo</label>
                <input
                  type="number"
                  min={0}
                  max={10}
                  value={profile.monthly_grace_quota}
                  onChange={(e) =>
                    void patchProfile({ monthly_grace_quota: Number(e.target.value) })
                  }
                  className="w-full px-3 py-2 rounded-xl yw-tabular"
                  style={{
                    background: "var(--yw-surface-2)",
                    border: "1px solid var(--yw-border)",
                    color: "var(--yw-ink)",
                  }}
                />
              </div>
              <div className="space-y-1">
                <label className="font-semibold block">Quiet Hours Start</label>
                <input
                  type="time"
                  value={profile.quiet_hours_start}
                  onChange={(e) => void patchProfile({ quiet_hours_start: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl yw-tabular"
                  style={{
                    background: "var(--yw-surface-2)",
                    border: "1px solid var(--yw-border)",
                    color: "var(--yw-ink)",
                  }}
                />
              </div>
              <div className="space-y-1">
                <label className="font-semibold block">Quiet Hours End</label>
                <input
                  type="time"
                  value={profile.quiet_hours_end}
                  onChange={(e) => void patchProfile({ quiet_hours_end: e.target.value })}
                  className="w-full px-3 py-2 rounded-xl yw-tabular"
                  style={{
                    background: "var(--yw-surface-2)",
                    border: "1px solid var(--yw-border)",
                    color: "var(--yw-ink)",
                  }}
                />
              </div>
            </div>
            <p className="text-[11px] leading-relaxed" style={{ color: "var(--yw-ink-faint)" }}>
              Secrets are saved directly to your OS Keychain—never to SQLite or git. Daily coach
              calls are capped at {profile.daily_call_cap}/day to protect your subscription quota.
            </p>
          </div>

          {/* Connect Your Agent (MCP) */}
          <div className="yw-card p-5 sm:p-6 space-y-3.5">
            <div>
              <h3 className="yw-serif text-xl font-semibold">Connect Your Agent (MCP)</h3>
              <p className="text-xs mt-0.5" style={{ color: "var(--yw-ink-muted)" }}>
                Uses scoped <code className="yw-mono">agent-token</code> — agents can read progress,
                log today&apos;s tasks, and draft proposals, never read secrets or settings.
              </p>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
              {data.mcp_clients.map((c) => (
                <div
                  key={c.id}
                  className="yw-card-soft px-3.5 py-2.5 flex items-center justify-between gap-2"
                >
                  <div className="min-w-0">
                    <div className="font-semibold truncate">{c.label}</div>
                    <div className="text-[10px]" style={{ color: "var(--yw-ink-faint)" }}>
                      {c.connected ? "Connected" : c.detected ? "Detected" : "Not detected"}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => void handleToggleMcp(c.id, c.connected)}
                    className="px-3 py-1 rounded-full font-semibold cursor-pointer shrink-0 transition"
                    style={{
                      background: c.connected ? "var(--yw-sage-soft)" : "var(--yw-accent-soft)",
                      color: c.connected ? "var(--yw-sage)" : "var(--yw-accent)",
                    }}
                  >
                    {c.connected ? "Remove" : "Connect"}
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
