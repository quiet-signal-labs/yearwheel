import { type FormEvent, useEffect, useRef, useState } from "react";
import { ArrowUp, Check, Share2, Sparkles, X } from "lucide-react";
import {
  api,
  type CoachChatResponse,
  type CoachStatePayload,
  type ProfileSettings,
} from "../api/client";
import { ShareCardModal } from "../components/share/ShareCardModal";

const TONES: Array<{ key: ProfileSettings["coach_tone"]; label: string }> = [
  { key: "warm_mentor", label: "Warm Mentor" },
  { key: "direct_accountability", label: "Direct" },
  { key: "calm_stoic", label: "Stoic" },
];

export function CoachPage() {
  const [state, setState] = useState<CoachStatePayload | null>(null);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [lastActions, setLastActions] = useState<CoachChatResponse["executed"] | null>(null);
  const [shareOpen, setShareOpen] = useState(false);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const bottomRef = useRef<HTMLDivElement | null>(null);

  async function load() {
    try {
      const res = await api.getCoachState();
      setState(res);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Coach");
    }
  }

  useEffect(() => {
    void load();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [state?.messages.length, state?.pending_proposals.length, sending]);

  async function sendText(text: string) {
    const cleaned = text.trim();
    if (!cleaned || sending) return;
    setSending(true);
    setError(null);
    setLastActions(null);
    setInput("");
    try {
      const res = await api.sendCoachMessage(cleaned, "coach");
      setLastActions(res.executed);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Coach could not respond right now");
    } finally {
      setSending(false);
    }
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    void sendText(input);
  }

  async function handleToneChange(tone: ProfileSettings["coach_tone"]) {
    try {
      await api.updateSettings({ coach_tone: tone });
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update tone");
    }
  }

  async function handleApplyProposal(id: number) {
    try {
      await api.applyProposal(id);
      setNotice("Saved cleanly to your Yearwheel journal.");
      window.setTimeout(() => setNotice(null), 3000);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to apply proposal");
    }
  }

  async function handleDismissProposal(id: number) {
    try {
      await api.dismissProposal(id);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to dismiss proposal");
    }
  }

  if (!state) {
    return (
      <div className="max-w-3xl mx-auto yw-card p-8 text-sm" style={{ color: "var(--yw-ink-muted)" }}>
        {error ?? "Opening your Coach conversation…"}
      </div>
    );
  }

  const isFreshUser = state.onboarding_status !== "completed";
  const hasExecutedActions =
    lastActions &&
    (lastActions.completed_tasks.length > 0 ||
      lastActions.uncompleted_tasks.length > 0 ||
      lastActions.added_tasks.length > 0 ||
      lastActions.grace_pass_applied);

  const quickPrompts = isFreshUser
    ? [
        "I'm brand new — walk me through setting up my 1-year challenge.",
        "Help me rate my 11 life areas and pick 3 focus areas for this quarter.",
      ]
    : [
        "I finished my morning walk and stillness today — check those off.",
        "Run my weekly review and tell me what pattern you notice.",
        "Let's re-score my Wheel of Life for this month.",
      ];

  return (
    <>
      {/* Full-Height Traditional Chat Layout (Fixed Bottom Composer + Scrolling Stream) */}
      <div className="max-w-3xl mx-auto flex flex-col h-[calc(100vh-118px)] min-h-[520px]">
        {/* Quiet Compact Top Bar */}
        <div
          className="shrink-0 flex flex-wrap items-center justify-between gap-3 pb-3.5"
          style={{ borderBottom: "1px solid var(--yw-border)" }}
        >
          <div className="flex items-center gap-2.5">
            <h1 className="yw-serif text-2xl font-semibold leading-none">Coach</h1>
            <span
              className="text-[11px] px-2.5 py-0.5 rounded-full"
              style={{ background: "var(--yw-surface)", border: "1px solid var(--yw-border)", color: "var(--yw-ink-faint)" }}
            >
              {isFreshUser ? "Onboarding" : state.brain_provider}
            </span>
          </div>

          <div className="flex items-center gap-2">
            <div
              className="inline-flex p-0.5 rounded-full text-[11px] font-medium"
              style={{ background: "var(--yw-surface)", border: "1px solid var(--yw-border)" }}
            >
              {TONES.map((t) => {
                const active = state.coach_tone === t.key;
                return (
                  <button
                    key={t.key}
                    type="button"
                    onClick={() => void handleToneChange(t.key)}
                    className="px-2.5 py-1 rounded-full transition cursor-pointer"
                    style={{
                      background: active ? "var(--yw-accent)" : "transparent",
                      color: active ? "#FFFDF8" : "var(--yw-ink-muted)",
                    }}
                  >
                    {t.label}
                  </button>
                );
              })}
            </div>

            <button
              type="button"
              onClick={() => setShareOpen(true)}
              className="px-3 py-1.5 rounded-full text-xs font-semibold inline-flex items-center gap-1.5 cursor-pointer transition"
              style={{
                background: "var(--yw-surface)",
                border: "1px solid var(--yw-border)",
                color: "var(--yw-ink)",
              }}
            >
              <Share2 className="w-3.5 h-3.5" style={{ color: "var(--yw-accent)" }} />
              Share Card
            </button>
          </div>
        </div>

        {/* Scrolling Conversation Stream */}
        <div className="flex-1 overflow-y-auto py-6 space-y-5 pr-1">
          {error && (
            <div
              className="yw-card px-4 py-3 text-xs font-medium"
              style={{
                background: "var(--yw-terracotta-soft)",
                color: "var(--yw-terracotta)",
                borderColor: "var(--yw-terracotta)",
              }}
            >
              {error}
            </div>
          )}

          {notice && (
            <div
              className="yw-card px-4 py-3 text-xs font-medium"
              style={{ background: "var(--yw-sage-soft)", color: "var(--yw-sage)" }}
            >
              ✓ {notice}
            </div>
          )}

          {/* Empty State: Auto-adapts to Brand-New User vs Established User */}
          {state.messages.length === 0 && (
            <div className="py-10 text-center space-y-5 max-w-xl mx-auto">
              <div
                className="w-11 h-11 rounded-2xl mx-auto flex items-center justify-center"
                style={{ background: "var(--yw-accent-soft)", color: "var(--yw-accent)" }}
              >
                <Sparkles className="w-5 h-5" />
              </div>
              <div className="space-y-2">
                <h2 className="yw-serif text-3xl font-semibold">
                  {isFreshUser
                    ? "Let's build your 1-Year Challenge."
                    : "How is your day going?"}
                </h2>
                <p className="text-sm leading-relaxed" style={{ color: "var(--yw-ink-muted)" }}>
                  {isFreshUser
                    ? "Your journal looks brand new—I'll ask you a few relaxed questions about your 11 life areas, help you pick 2–3 focus areas with WOOP plans, and save everything once you approve it."
                    : "Tell me what you checked off today, talk through a rough patch, ask for a weekly review, or re-score your Wheel—all right here in one conversation."}
                </p>
              </div>
              <div className="flex flex-col sm:flex-row flex-wrap justify-center gap-2 pt-2">
                {quickPrompts.map((p) => (
                  <button
                    key={p}
                    type="button"
                    disabled={sending}
                    onClick={() => void sendText(p)}
                    className="px-4 py-2.5 rounded-2xl text-xs font-medium text-left cursor-pointer transition"
                    style={{
                      background: "var(--yw-surface)",
                      border: "1px solid var(--yw-border)",
                      color: "var(--yw-ink)",
                    }}
                  >
                    &ldquo;{p}&rdquo;
                  </button>
                ))}
              </div>
            </div>
          )}

          {/* Messages */}
          {state.messages.map((m) => (
            <div
              key={m.id}
              className={`flex flex-col ${m.role === "user" ? "items-end" : "items-start"}`}
            >
              {m.role === "user" ? (
                <div
                  className="max-w-[82%] px-4 py-3 rounded-2xl text-sm leading-relaxed whitespace-pre-wrap"
                  style={{ background: "var(--yw-accent)", color: "#FFFDF8" }}
                >
                  {m.content}
                </div>
              ) : (
                <div className="max-w-[92%] space-y-1">
                  <div
                    className="yw-card px-5 py-4 text-[15px] leading-relaxed whitespace-pre-wrap yw-personal"
                  >
                    {m.content}
                  </div>
                  {m.provider_used && (
                    <span
                      className="text-[10px] px-1.5 yw-tabular block"
                      style={{ color: "var(--yw-ink-faint)" }}
                    >
                      {m.provider_used}
                      {m.duration_ms ? ` · ${(m.duration_ms / 1000).toFixed(1)}s` : ""}
                    </span>
                  )}
                </div>
              )}
            </div>
          ))}

          {/* Executed Immediate Daily Actions Pill */}
          {hasExecutedActions && lastActions && (
            <div
              className="px-4 py-2.5 rounded-2xl text-xs flex flex-wrap gap-2.5"
              style={{ background: "var(--yw-sage-soft)", color: "var(--yw-sage)" }}
            >
              {lastActions.completed_tasks.map((t) => (
                <span key={`done-${t}`}>✓ Checked off: {t}</span>
              ))}
              {lastActions.added_tasks.map((t) => (
                <span key={`add-${t}`}>+ Added to today: {t}</span>
              ))}
              {lastActions.grace_pass_applied && <span>✓ Applied 1 Grace Pass today</span>}
            </div>
          )}

          {/* Inline Pending Proposals right in the Chat Flow */}
          {state.pending_proposals.map((prop) => (
            <div
              key={prop.id}
              className="yw-card p-5 space-y-3"
              style={{ borderLeft: "3px solid var(--yw-terracotta)" }}
            >
              <div>
                <span
                  className="text-[10px] uppercase tracking-wider font-semibold px-2.5 py-0.5 rounded-full"
                  style={{
                    background: "var(--yw-terracotta-soft)",
                    color: "var(--yw-terracotta)",
                  }}
                >
                  Waiting for your OK · {prop.kind.replace("_", " ")}
                </span>
                <h3 className="yw-serif text-lg font-semibold mt-1">{prop.summary}</h3>
              </div>
              <pre
                className="yw-card-soft p-3 text-[11px] yw-mono overflow-x-auto max-h-44"
                style={{ color: "var(--yw-ink-muted)" }}
              >
                {JSON.stringify(prop.payload, null, 2)}
              </pre>
              <div className="flex items-center gap-2 text-xs">
                <button
                  type="button"
                  onClick={() => void handleApplyProposal(prop.id)}
                  className="px-4 py-1.5 rounded-full font-semibold inline-flex items-center gap-1.5 cursor-pointer"
                  style={{ background: "var(--yw-accent)", color: "#FFFDF8" }}
                >
                  <Check className="w-3.5 h-3.5" /> Apply to Yearwheel
                </button>
                <button
                  type="button"
                  onClick={() => void handleDismissProposal(prop.id)}
                  className="px-3.5 py-1.5 rounded-full font-medium inline-flex items-center gap-1 cursor-pointer"
                  style={{
                    background: "var(--yw-surface-2)",
                    border: "1px solid var(--yw-border)",
                    color: "var(--yw-ink-muted)",
                  }}
                >
                  <X className="w-3.5 h-3.5" /> Dismiss
                </button>
              </div>
            </div>
          ))}

          {sending && (
            <div className="text-xs italic px-2" style={{ color: "var(--yw-ink-faint)" }}>
              Coach is thinking…
            </div>
          )}

          <div ref={bottomRef} />
        </div>

        {/* Fixed Bottom Composer (Claude / Antigravity Feel) */}
        <div className="shrink-0 pt-3">
          <form
            onSubmit={handleSubmit}
            className="yw-card p-2 pl-4 flex items-center gap-2"
            style={{ borderColor: "var(--yw-border-strong)" }}
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              disabled={sending}
              placeholder={
                isFreshUser
                  ? "Tell me about where your life stands today…"
                  : "Tell your coach what you finished, or ask for a check-in…"
              }
              className="flex-1 bg-transparent py-2 text-sm outline-none"
              style={{ color: "var(--yw-ink)" }}
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              aria-label="Send message"
              className="w-9 h-9 rounded-full flex items-center justify-center shrink-0 cursor-pointer disabled:opacity-40 transition"
              style={{ background: "var(--yw-accent)", color: "#FFFDF8" }}
            >
              <ArrowUp className="w-4 h-4" />
            </button>
          </form>
        </div>
      </div>

      <ShareCardModal
        open={shareOpen}
        onClose={() => setShareOpen(false)}
        buddyCard={state.buddy_card}
        areas={state.areas}
      />
    </>
  );
}
