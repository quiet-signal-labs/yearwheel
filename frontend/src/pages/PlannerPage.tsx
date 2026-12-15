import { type FormEvent, useEffect, useState } from "react";
import { ChevronLeft, ChevronRight, Plus, ShieldCheck, Sparkles, Trash2 } from "lucide-react";
import { api, type PlannerDayView, type TodaysLever } from "../api/client";

const SECTION_META: Array<{ key: "today" | "morning" | "midday" | "evening"; label: string }> = [
  { key: "today", label: "Just for this day" },
  { key: "morning", label: "Morning" },
  { key: "midday", label: "Mid-Day" },
  { key: "evening", label: "Evening" },
];

function shiftIsoDate(iso: string, deltaDays: number): string {
  const [y, m, d] = iso.split("-").map(Number);
  const dt = new Date(Date.UTC(y, m - 1, d + deltaDays));
  return dt.toISOString().slice(0, 10);
}

export function PlannerPage() {
  const [day, setDay] = useState<PlannerDayView | null>(null);
  const [lever, setLever] = useState<TodaysLever | null>(null);
  const [selectedDate, setSelectedDate] = useState<string | undefined>(undefined);
  const [newTitle, setNewTitle] = useState<string>("");
  const [newSection, setNewSection] = useState<"today" | "morning" | "midday" | "evening">("today");
  const [comingTitle, setComingTitle] = useState<string>("");
  const [comingDate, setComingDate] = useState<string>("");
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function loadDay(dateStr?: string) {
    try {
      const [res, wheelRes] = await Promise.all([api.getPlanner(dateStr), api.getWheel()]);
      setDay(res);
      setLever(wheelRes.insights.todays_lever);
      setError(null);
      if (!comingDate) {
        setComingDate(shiftIsoDate(res.today_date, 1));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Daily Planner");
    }
  }

  useEffect(() => {
    void loadDay(selectedDate);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedDate]);

  if (error) {
    return (
      <div className="yw-card p-6 text-sm" style={{ color: "var(--yw-terracotta)" }}>
        {error}
      </div>
    );
  }
  if (!day) {
    return (
      <div className="yw-card p-8 text-sm" style={{ color: "var(--yw-ink-muted)" }}>
        Opening today&apos;s journal page…
      </div>
    );
  }

  async function handleToggle(taskId: number, completed: boolean) {
    await api.toggleTask(taskId, completed);
    await loadDay(selectedDate);
  }

  async function handleDelete(taskId: number) {
    await api.deleteTask(taskId);
    await loadDay(selectedDate);
  }

  async function handleAddTask(e: FormEvent) {
    e.preventDefault();
    if (!newTitle.trim() || !day) return;
    await api.addTask({
      title: newTitle.trim(),
      task_date: day.selected_date,
      section: newSection,
    });
    setNewTitle("");
    await loadDay(selectedDate);
  }

  async function handleAddComingUp(e: FormEvent) {
    e.preventDefault();
    if (!comingTitle.trim() || !comingDate) return;
    await api.addTask({
      title: comingTitle.trim(),
      task_date: comingDate,
      section: "today",
    });
    setComingTitle("");
    await loadDay(selectedDate);
  }

  async function handleGracePass() {
    if (!day) return;
    try {
      const status = await api.applyGracePass(day.selected_date, "Protected via dashboard");
      setNotice(
        `Day protected with 1 Grace Pass (${status.remaining} left in ${status.month_key}). All active streaks preserved.`
      );
      await loadDay(selectedDate);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not apply Grace Pass");
    }
  }

  async function handleAckFreshStart() {
    await api.ackFreshStart();
    await loadDay(selectedDate);
  }

  return (
    <div className="space-y-6">
      {/* Header + Week Nav + Grace Pass Pill */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div
            className="text-xs uppercase tracking-widest font-medium mb-1"
            style={{ color: "var(--yw-ink-muted)" }}
          >
            Daily Execution · Lined-Paper Planner
          </div>
          <h1 className="yw-serif text-3xl sm:text-4xl font-semibold leading-tight">
            {day.weekday_label}
          </h1>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs font-medium">
          <div
            className="inline-flex items-center rounded-full p-1"
            style={{ background: "var(--yw-surface)", border: "1px solid var(--yw-border)" }}
          >
            <button
              type="button"
              onClick={() => setSelectedDate(shiftIsoDate(day.selected_date, -7))}
              className="px-2.5 py-1 rounded-full inline-flex items-center gap-1 cursor-pointer"
              style={{ color: "var(--yw-ink-muted)" }}
            >
              <ChevronLeft className="w-3.5 h-3.5" /> Week
            </button>
            <button
              type="button"
              onClick={() => setSelectedDate(day.today_date)}
              className="px-3 py-1 rounded-full font-semibold cursor-pointer"
              style={{ color: "var(--yw-accent)" }}
            >
              Today
            </button>
            <button
              type="button"
              onClick={() => setSelectedDate(shiftIsoDate(day.selected_date, 7))}
              className="px-2.5 py-1 rounded-full inline-flex items-center gap-1 cursor-pointer"
              style={{ color: "var(--yw-ink-muted)" }}
            >
              Week <ChevronRight className="w-3.5 h-3.5" />
            </button>
          </div>

          <span
            className="px-3.5 py-2 rounded-full inline-flex items-center gap-1.5 yw-tabular"
            style={{ background: "var(--yw-surface)", border: "1px solid var(--yw-border)" }}
          >
            <ShieldCheck className="w-3.5 h-3.5" style={{ color: "var(--yw-sage)" }} />
            <strong>{day.grace_reserves.remaining}</strong> of {day.grace_reserves.quota} Grace
            Passes left
          </span>
        </div>
      </div>

      {/* Zero-Guilt Fresh Start Re-Entry Banner */}
      {day.fresh_start.show && (
        <div
          className="yw-card p-5 sm:p-6 flex flex-wrap items-start justify-between gap-4"
          style={{ borderLeft: "4px solid var(--yw-sage)" }}
        >
          <div className="space-y-1 max-w-2xl">
            <span
              className="text-[11px] uppercase tracking-wider font-semibold px-2.5 py-0.5 rounded-full"
              style={{ background: "var(--yw-sage-soft)", color: "var(--yw-sage)" }}
            >
              Fresh Start · Zero Guilt
            </span>
            <h2 className="yw-serif text-2xl font-semibold pt-1">
              Welcome back — clean slate today.
            </h2>
            <p className="text-xs leading-relaxed" style={{ color: "var(--yw-ink-muted)" }}>
              {day.fresh_start.message}
            </p>
          </div>
          <button
            type="button"
            onClick={() => void handleAckFreshStart()}
            className="px-4 py-2 rounded-full text-xs font-semibold cursor-pointer"
            style={{ background: "var(--yw-sage)", color: "#FFFDF8" }}
          >
            Start Fresh Today ✓
          </button>
        </div>
      )}

      {/* Today's Lever (Bridges Wheel Spotlight gap right into today's execution) */}
      {lever && day.selected_date === day.today_date && (
        <div
          className="yw-card px-5 py-3.5 flex flex-wrap items-center gap-2.5"
          style={{ borderLeft: "3px solid var(--yw-accent)" }}
        >
          <span
            className="text-[11px] font-semibold uppercase tracking-wider px-2.5 py-1 rounded-full shrink-0 inline-flex items-center gap-1"
            style={{ background: "var(--yw-accent-soft)", color: "var(--yw-accent)" }}
          >
            <Sparkles className="w-3 h-3" /> Today&apos;s Lever
          </span>
          <p className="text-sm">
            <strong className="font-semibold">
              {lever.area_name} ({lever.area_score.toFixed(1).replace(/\.0$/, "")})
            </strong>{" "}
            <span style={{ color: "var(--yw-ink-muted)" }}>{lever.prompt}</span>{" "}
            <span className="yw-personal">&ldquo;{lever.action_title}&rdquo;</span>
          </p>
        </div>
      )}

      {/* 7-Day Week Strip */}
      <div className="grid grid-cols-7 gap-2">
        {day.week_strip.map((d) => (
          <button
            key={d.date}
            type="button"
            onClick={() => setSelectedDate(d.date)}
            className="p-2.5 rounded-2xl text-left transition cursor-pointer"
            style={{
              background: d.is_selected ? "var(--yw-gold-soft)" : "var(--yw-surface)",
              border: `1px solid ${d.is_selected ? "var(--yw-gold-border)" : "var(--yw-border)"}`,
            }}
          >
            <div className="flex items-baseline justify-between">
              <span className="text-[11px]" style={{ color: "var(--yw-ink-muted)" }}>
                {d.dow}
              </span>
              <span className="text-sm font-semibold yw-tabular">{d.day_num}</span>
            </div>
            <div
              className="h-1.5 w-full rounded-full mt-2 overflow-hidden"
              style={{ background: "var(--yw-border)" }}
            >
              <div
                className="h-full rounded-full transition-all duration-300"
                style={{
                  width: `${d.pct}%`,
                  background: d.has_grace_pass ? "var(--yw-sage)" : "var(--yw-accent)",
                }}
              />
            </div>
            <div
              className="text-[10px] truncate mt-1.5 hidden sm:block"
              style={{ color: "var(--yw-ink-muted)" }}
            >
              {d.has_grace_pass ? "Grace protected" : d.preview_label || "\u00A0"}
            </div>
          </button>
        ))}
      </div>

      {/* Main Notebook + Right Rail */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-8 yw-card yw-notebook p-5 sm:p-7 space-y-6">
          {/* Day-7 Anchor & Progress Header */}
          <div className="pl-9 flex flex-wrap items-center justify-between gap-2 pb-3 yw-ruled text-xs">
            <div className="flex flex-wrap items-center gap-2">
              {day.has_seven_day_anchor ? (
                <>
                  <span
                    className="px-2.5 py-0.5 rounded-full font-semibold"
                    style={{
                      background: "var(--yw-gold-soft)",
                      border: "1px solid var(--yw-gold-border)",
                      color: "var(--yw-ink)",
                    }}
                  >
                    ★ 7-Day Anchor Reached
                  </span>
                  <span style={{ color: "var(--yw-ink-muted)" }}>
                    {day.top_anchor_streaks.slice(0, 2).join(" · ")}
                  </span>
                </>
              ) : (
                <span style={{ color: "var(--yw-ink-muted)" }}>
                  Tap a line to check off today&apos;s small promises.
                </span>
              )}
            </div>
            <span className="yw-tabular font-semibold" style={{ color: "var(--yw-accent)" }}>
              {day.completed_count} of {day.total_count} ({day.completion_pct}%)
            </span>
          </div>

          {SECTION_META.map((sec) => {
            const items = day.sections[sec.key];
            const done = items.filter((i) => i.is_completed).length;
            return (
              <div key={sec.key}>
                <div className="pl-9 flex items-center justify-between pb-2 yw-ruled">
                  <h3
                    className="text-xs font-semibold uppercase tracking-wider"
                    style={{ color: "var(--yw-ink-muted)" }}
                  >
                    {sec.label}
                  </h3>
                  <span className="text-xs yw-tabular" style={{ color: "var(--yw-ink-faint)" }}>
                    {done} of {items.length}
                  </span>
                </div>
                <div>
                  {items.length === 0 ? (
                    <div
                      className="pl-9 py-3 yw-ruled text-xs italic"
                      style={{ color: "var(--yw-ink-faint)" }}
                    >
                      Nothing scheduled here yet.
                    </div>
                  ) : (
                    items.map((item) => (
                      <div
                        key={item.id}
                        className="pl-9 flex items-center justify-between gap-3 py-3 yw-ruled group"
                      >
                        <label className="flex items-center gap-3 min-w-0 cursor-pointer select-none flex-1">
                          <input
                            type="checkbox"
                            checked={item.is_completed}
                            onChange={(e) => void handleToggle(item.id, e.target.checked)}
                            className="w-4 h-4 rounded shrink-0"
                            style={{ accentColor: "var(--yw-accent)" }}
                          />
                          <span
                            className={`yw-personal text-base ${
                              item.is_completed ? "yw-task-done" : ""
                            }`}
                          >
                            {item.title}
                          </span>
                        </label>
                        <div className="flex items-center gap-2 shrink-0">
                          {item.badge_label && (
                            <span
                              className="text-[11px] font-medium yw-tabular px-2.5 py-0.5 rounded-full"
                              style={{
                                background: item.is_spotlight
                                  ? "var(--yw-accent-soft)"
                                  : "var(--yw-sage-soft)",
                                color: item.is_spotlight
                                  ? "var(--yw-accent)"
                                  : "var(--yw-sage)",
                              }}
                            >
                              {item.badge_label}
                            </span>
                          )}
                          {item.routine_id === null && (
                            <button
                              type="button"
                              onClick={() => void handleDelete(item.id)}
                              title="Remove task"
                              className="opacity-0 group-hover:opacity-70 hover:!opacity-100 p-1 cursor-pointer transition"
                              style={{ color: "var(--yw-ink-faint)" }}
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          )}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            );
          })}

          {/* Inline Add Task */}
          <form onSubmit={(e) => void handleAddTask(e)} className="pl-9 flex flex-wrap gap-2 pt-2">
            <input
              type="text"
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              placeholder="+ Add a small promise for this day…"
              className="flex-1 min-w-[200px] px-3.5 py-2 rounded-xl text-sm yw-personal outline-none"
              style={{
                background: "var(--yw-surface-2)",
                border: "1px solid var(--yw-border)",
                color: "var(--yw-ink)",
              }}
            />
            <select
              value={newSection}
              onChange={(e) =>
                setNewSection(e.target.value as "today" | "morning" | "midday" | "evening")
              }
              className="px-3 py-2 rounded-xl text-xs outline-none"
              style={{
                background: "var(--yw-surface-2)",
                border: "1px solid var(--yw-border)",
                color: "var(--yw-ink-muted)",
              }}
            >
              {SECTION_META.map((s) => (
                <option key={s.key} value={s.key}>
                  {s.label}
                </option>
              ))}
            </select>
            <button
              type="submit"
              className="px-4 py-2 rounded-xl text-xs font-semibold inline-flex items-center gap-1 cursor-pointer"
              style={{ background: "var(--yw-accent)", color: "#FFFDF8" }}
            >
              <Plus className="w-3.5 h-3.5" /> Add
            </button>
          </form>
        </div>

        {/* Right Rail: Emergency Reserves + Coming Up */}
        <div className="lg:col-span-4 space-y-4">
          <div className="yw-card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="yw-serif text-lg font-semibold">Emergency Reserves</h3>
              <span
                className="text-xs font-semibold yw-tabular px-2.5 py-0.5 rounded-full"
                style={{ background: "var(--yw-sage-soft)", color: "var(--yw-sage)" }}
              >
                {day.grace_reserves.remaining} / {day.grace_reserves.quota} left
              </span>
            </div>
            <p className="text-xs leading-relaxed" style={{ color: "var(--yw-ink-muted)" }}>
              Life happens. Spend a monthly Grace Pass on an unavoidable off-day to protect your
              streaks without resetting to zero.
            </p>
            <button
              type="button"
              disabled={day.grace_reserves.protected_today || day.grace_reserves.remaining <= 0}
              onClick={() => void handleGracePass()}
              className="w-full py-2 rounded-xl text-xs font-semibold transition cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
              style={{
                background: "var(--yw-surface-2)",
                border: "1px solid var(--yw-border)",
                color: "var(--yw-ink)",
              }}
            >
              {day.grace_reserves.protected_today
                ? "✓ Day Protected with Grace Pass"
                : day.grace_reserves.remaining <= 0
                ? "All Monthly Grace Passes Used"
                : "Protect This Day with 1 Grace Pass"}
            </button>
            {notice && (
              <div
                className="text-xs font-medium px-3 py-2 rounded-lg"
                style={{ background: "var(--yw-sage-soft)", color: "var(--yw-sage)" }}
              >
                {notice}
              </div>
            )}
          </div>

          <div className="yw-card p-5 space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="yw-serif text-lg font-semibold">Coming Up</h3>
              <span className="text-xs" style={{ color: "var(--yw-ink-faint)" }}>
                Auto-appears on date
              </span>
            </div>
            <div className="divide-y text-sm" style={{ borderColor: "var(--yw-rule-line)" }}>
              {day.coming_up.length === 0 ? (
                <div className="py-3 text-xs italic" style={{ color: "var(--yw-ink-faint)" }}>
                  No upcoming dated items yet.
                </div>
              ) : (
                day.coming_up.map((item) => (
                  <div key={item.id} className="py-2.5 flex items-start justify-between gap-2">
                    <div>
                      <div
                        className="text-[11px] font-semibold yw-tabular"
                        style={{ color: "var(--yw-accent)" }}
                      >
                        {item.task_date} · in {item.days_until}{" "}
                        {item.days_until === 1 ? "day" : "days"}
                      </div>
                      <div className="yw-personal">{item.title}</div>
                    </div>
                    {item.area_name && (
                      <span
                        className="text-[11px] px-2 py-0.5 rounded-full shrink-0"
                        style={{
                          background: "var(--yw-surface-2)",
                          color: "var(--yw-ink-muted)",
                        }}
                      >
                        {item.area_name.split(" ")[0]}
                      </span>
                    )}
                  </div>
                ))
              )}
            </div>

            <form
              onSubmit={(e) => void handleAddComingUp(e)}
              className="pt-2 space-y-2"
              style={{ borderTop: "1px solid var(--yw-rule-line)" }}
            >
              <input
                type="date"
                value={comingDate}
                onChange={(e) => setComingDate(e.target.value)}
                className="w-full px-3 py-1.5 rounded-lg text-xs"
                style={{
                  background: "var(--yw-surface-2)",
                  border: "1px solid var(--yw-border)",
                  color: "var(--yw-ink)",
                }}
              />
              <div className="flex gap-2">
                <input
                  type="text"
                  value={comingTitle}
                  onChange={(e) => setComingTitle(e.target.value)}
                  placeholder="Dated event or reminder…"
                  className="flex-1 px-3 py-1.5 rounded-lg text-xs yw-personal outline-none"
                  style={{
                    background: "var(--yw-surface-2)",
                    border: "1px solid var(--yw-border)",
                    color: "var(--yw-ink)",
                  }}
                />
                <button
                  type="submit"
                  className="px-3 py-1.5 rounded-lg text-xs font-semibold cursor-pointer"
                  style={{ background: "var(--yw-accent)", color: "#FFFDF8" }}
                >
                  Add
                </button>
              </div>
            </form>
          </div>
        </div>
      </div>
    </div>
  );
}
