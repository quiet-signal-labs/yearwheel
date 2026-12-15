import { useEffect, useState } from "react";
import { Check, ChevronDown, Pencil, Share2, Star } from "lucide-react";
import {
  api,
  type AreaOverview,
  type BuddyCard,
  type QuarterlyGoal,
  type WheelPayload,
} from "../api/client";
import { WheelChart } from "../components/wheel/WheelChart";
import { TrajectoryChart } from "../components/trajectory/TrajectoryChart";
import { WoopGoalCards } from "../components/goals/WoopGoalCards";
import { ShareCardModal } from "../components/share/ShareCardModal";

function fmt(n: number): string {
  return n.toFixed(1).replace(/\.0$/, "");
}

export function WheelPage() {
  const [data, setData] = useState<WheelPayload | null>(null);
  const [goals, setGoals] = useState<QuarterlyGoal[]>([]);
  const [buddyCard, setBuddyCard] = useState<BuddyCard | null>(null);
  const [shareOpen, setShareOpen] = useState<boolean>(false);
  const [selectedAreaId, setSelectedAreaId] = useState<string>("");
  const [selectedMonth, setSelectedMonth] = useState<number>(1);
  const [showBaseline, setShowBaseline] = useState<boolean>(true);
  const [editingVision, setEditingVision] = useState<boolean>(false);
  const [visionDraft, setVisionDraft] = useState<string>("");
  const [pendingSwing, setPendingSwing] = useState<{
    areaId: string;
    fromScore: number;
    toScore: number;
  } | null>(null);
  const [savedPing, setSavedPing] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function loadAll() {
    try {
      const [wheelRes, goalsRes, buddyRes] = await Promise.all([
        api.getWheel(),
        api.getGoals(),
        api.getBuddyCard(),
      ]);
      setData(wheelRes);
      setGoals(goalsRes.goals);
      setBuddyCard(buddyRes);
      setError(null);
      if (!selectedAreaId && wheelRes.overview.areas.length > 0) {
        const firstSpot = wheelRes.overview.areas.find((a) => a.is_spotlight);
        setSelectedAreaId(firstSpot?.id ?? wheelRes.overview.areas[0].id);
      }
      const recordedTicks = wheelRes.overview.trajectory.filter((t) => t.score !== null);
      if (recordedTicks.length > 0) {
        setSelectedMonth(recordedTicks[recordedTicks.length - 1].month_index);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Wheel data");
    }
  }

  useEffect(() => {
    void loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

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
        Loading your Wheel of Life…
      </div>
    );
  }

  const { overview, insights } = data;
  const activeArea =
    overview.areas.find((a) => a.id === selectedAreaId) ?? overview.areas[0];
  const spotlightAreas = overview.areas.filter((a) => a.is_spotlight);
  const maintainAreas = overview.areas.filter((a) => !a.is_spotlight);
  const selectedTick =
    overview.trajectory.find((t) => t.month_index === selectedMonth) ??
    overview.trajectory[0];

  function selectArea(id: string) {
    setSelectedAreaId(id);
    setEditingVision(false);
    setPendingSwing(null);
  }

  async function commitScore(
    areaId: string,
    score: number,
    kind: "manual" | "pulse" = "manual"
  ) {
    try {
      const updated = await api.updateAreaScore(areaId, score, kind);
      setData(updated);
      setPendingSwing(null);
      setSavedPing(kind === "pulse" ? "Logged as Today Pulse (smoothed) ✓" : "Saved ✓");
      window.setTimeout(() => setSavedPing(null), 2400);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update score");
    }
  }

  function handleScoreInput(area: AreaOverview, nextScore: number) {
    // Behavioral Basis (RESEARCH.md §7 — Schwarz & Clore, 1983; Kahneman Peak-End):
    // A >= 3.0 single-move swing triggers a gentle perspective check rather than
    // silently whipsawing the 12-month trajectory.
    if (Math.abs(nextScore - area.current_score) >= 3.0) {
      setPendingSwing({
        areaId: area.id,
        fromScore: area.current_score,
        toScore: nextScore,
      });
      return;
    }
    void commitScore(area.id, nextScore, "manual");
  }

  async function handleToggleSpotlight(areaId: string) {
    const current = overview.spotlight_area_ids;
    const next = current.includes(areaId)
      ? current.filter((id) => id !== areaId)
      : [...current, areaId];
    if (next.length > 3) return;
    try {
      const updated = await api.setSpotlights(next, overview.quarter_label);
      setData(updated);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update spotlights");
    }
  }

  async function handleSaveVision(areaId: string) {
    if (!visionDraft.trim()) return;
    try {
      await api.updateVision(areaId, visionDraft.trim());
      setEditingVision(false);
      await loadAll();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save vision");
    }
  }

  async function handleToggleMilestone(milestoneId: number, completed: boolean) {
    try {
      await api.toggleMilestone(milestoneId, completed);
      const goalsRes = await api.getGoals();
      setGoals(goalsRes.goals);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update milestone");
    }
  }

  function renderFolder(area: AreaOverview) {
    const isOpen = area.id === activeArea.id;
    const atMaxSpotlights = !area.is_spotlight && overview.spotlight_area_ids.length >= 3;

    return (
      <div
        key={area.id}
        className="rounded-xl transition-all duration-200 overflow-hidden"
        style={{
          background: isOpen ? "var(--yw-surface)" : "var(--yw-surface-2)",
          border: `1px solid ${
            isOpen
              ? area.is_spotlight
                ? "var(--yw-accent)"
                : "var(--yw-border-strong)"
              : "var(--yw-border)"
          }`,
          boxShadow: isOpen ? "0 6px 20px -12px rgba(30,27,24,0.16)" : "none",
        }}
      >
        {/* File-Cabinet Folder Tab Header */}
        <button
          type="button"
          onClick={() => selectArea(area.id)}
          className="w-full px-3.5 py-2.5 flex items-center justify-between gap-3 text-left cursor-pointer transition"
        >
          <div className="flex items-center gap-2 min-w-0">
            <span
              className="w-1.5 h-5 rounded-full shrink-0"
              style={{
                background: area.is_spotlight
                  ? "var(--yw-accent)"
                  : isOpen
                  ? "var(--yw-border-strong)"
                  : "var(--yw-border)",
              }}
            />
            <span
              className={`text-xs truncate ${isOpen ? "font-semibold" : "font-medium"}`}
              style={{
                color: isOpen
                  ? "var(--yw-ink)"
                  : area.is_spotlight
                  ? "var(--yw-accent)"
                  : "var(--yw-ink-muted)",
              }}
            >
              {area.is_spotlight ? `★ ${area.name}` : area.name}
            </span>
          </div>

          <div className="flex items-center gap-2 shrink-0 yw-tabular text-xs">
            {area.delta !== 0 && (
              <span
                className="text-[11px] font-medium"
                style={{
                  color: area.delta > 0 ? "var(--yw-sage)" : "var(--yw-terracotta)",
                }}
              >
                {area.delta > 0 ? `+${fmt(area.delta)}` : fmt(area.delta)}
              </span>
            )}
            <span
              className="yw-mono font-semibold w-7 text-right"
              style={{
                color: area.is_spotlight || isOpen ? "var(--yw-accent)" : "var(--yw-ink-muted)",
              }}
            >
              {fmt(area.current_score)}
            </span>
            <ChevronDown
              className={`w-3.5 h-3.5 transition-transform duration-200 ${
                isOpen ? "rotate-180" : ""
              }`}
              style={{ color: "var(--yw-ink-faint)" }}
            />
          </div>
        </button>

        {/* Opened Folder Drawer Body */}
        {isOpen && (
          <div
            className="px-4 pb-4 pt-3 space-y-3.5"
            style={{ borderTop: "1px solid var(--yw-rule-line)" }}
          >
            {/* Score Slider (30-Day Anchor + Big-Swing Perspective Check) */}
            <div className="space-y-2">
              <div className="flex items-center justify-between gap-3">
                <div className="text-xs yw-tabular" style={{ color: "var(--yw-ink-muted)" }}>
                  Last 30 days · Month 1: <strong>{fmt(area.baseline_score)}</strong> → Now:{" "}
                  <strong style={{ color: "var(--yw-accent)" }}>
                    {fmt(
                      pendingSwing && pendingSwing.areaId === area.id
                        ? pendingSwing.toScore
                        : area.current_score
                    )}
                  </strong>
                </div>
                <input
                  type="range"
                  min={0}
                  max={10}
                  step={0.5}
                  value={
                    pendingSwing && pendingSwing.areaId === area.id
                      ? pendingSwing.toScore
                      : area.current_score
                  }
                  onChange={(e) => handleScoreInput(area, parseFloat(e.target.value))}
                  className="w-32 sm:w-40"
                  style={{ accentColor: "var(--yw-accent)" }}
                />
              </div>

              {pendingSwing && pendingSwing.areaId === area.id ? (
                <div
                  className="p-3 rounded-xl space-y-2 text-xs"
                  style={{
                    background: "var(--yw-terracotta-soft)",
                    border: "1px solid var(--yw-border-strong)",
                  }}
                >
                  <p className="leading-snug">
                    <strong>
                      Big swing ({pendingSwing.toScore > pendingSwing.fromScore ? "+" : ""}
                      {fmt(pendingSwing.toScore - pendingSwing.fromScore)}):
                    </strong>{" "}
                    Rough/great single day, or a genuine 30-day shift?
                  </p>
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      type="button"
                      onClick={() =>
                        void commitScore(pendingSwing.areaId, pendingSwing.toScore, "pulse")
                      }
                      className="px-3 py-1 rounded-full font-semibold cursor-pointer"
                      style={{ background: "var(--yw-accent)", color: "#FFFDF8" }}
                    >
                      Log as Today Pulse (smoothed)
                    </button>
                    <button
                      type="button"
                      onClick={() =>
                        void commitScore(pendingSwing.areaId, pendingSwing.toScore, "manual")
                      }
                      className="px-3 py-1 rounded-full font-medium cursor-pointer"
                      style={{
                        background: "var(--yw-surface)",
                        border: "1px solid var(--yw-border)",
                      }}
                    >
                      Confirm 30-Day Shift
                    </button>
                    <button
                      type="button"
                      onClick={() => setPendingSwing(null)}
                      className="px-2 py-1 cursor-pointer"
                      style={{ color: "var(--yw-ink-muted)" }}
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                <div
                  className="flex items-center justify-between text-[11px]"
                  style={{ color: "var(--yw-ink-faint)" }}
                >
                  <span>Rate the past 30 days as a whole · past months stay intact.</span>
                  {savedPing && (
                    <span style={{ color: "var(--yw-sage)" }} className="font-semibold">
                      {savedPing}
                    </span>
                  )}
                </div>
              )}
            </div>

            {/* 1-Year Vision */}
            <div className="space-y-1">
              <div className="flex items-center justify-between">
                <span
                  className="text-[10px] uppercase tracking-wider font-semibold"
                  style={{ color: "var(--yw-ink-faint)" }}
                >
                  1-Year Vision
                </span>
                {!editingVision && (
                  <button
                    type="button"
                    onClick={() => {
                      setVisionDraft(area.vision);
                      setEditingVision(true);
                    }}
                    className="text-[11px] inline-flex items-center gap-1 cursor-pointer"
                    style={{ color: "var(--yw-accent)" }}
                  >
                    <Pencil className="w-3 h-3" /> Edit
                  </button>
                )}
              </div>

              {editingVision ? (
                <div className="space-y-2">
                  <textarea
                    rows={2}
                    value={visionDraft}
                    onChange={(e) => setVisionDraft(e.target.value)}
                    className="w-full p-2.5 rounded-lg text-sm yw-personal outline-none"
                    style={{
                      background: "var(--yw-surface-2)",
                      border: "1px solid var(--yw-border-strong)",
                      color: "var(--yw-ink)",
                    }}
                  />
                  <div className="flex items-center gap-2 text-xs">
                    <button
                      type="button"
                      onClick={() => void handleSaveVision(area.id)}
                      className="px-3 py-1 rounded-full font-semibold inline-flex items-center gap-1 cursor-pointer"
                      style={{ background: "var(--yw-accent)", color: "#FFFDF8" }}
                    >
                      <Check className="w-3 h-3" /> Save
                    </button>
                    <button
                      type="button"
                      onClick={() => setEditingVision(false)}
                      className="px-2.5 py-1 rounded-full cursor-pointer"
                      style={{ color: "var(--yw-ink-muted)" }}
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                <p className="yw-personal text-sm leading-relaxed">
                  {area.vision
                    ? `“${area.vision}”`
                    : "No 1-year vision yet — click Edit to describe what a 10 feels like."}
                </p>
              )}
            </div>

            {/* Spotlight Toggle */}
            <div className="pt-1 flex items-center justify-end">
              <button
                type="button"
                onClick={() => void handleToggleSpotlight(area.id)}
                disabled={atMaxSpotlights}
                className="px-3 py-1 rounded-full text-[11px] font-medium inline-flex items-center gap-1.5 transition cursor-pointer disabled:opacity-45 disabled:cursor-not-allowed"
                style={{
                  background: "var(--yw-surface-2)",
                  border: "1px solid var(--yw-border)",
                  color: "var(--yw-ink-muted)",
                }}
              >
                <Star className="w-3 h-3" />
                {area.is_spotlight
                  ? `Remove from ${overview.quarter_label} Focus`
                  : atMaxSpotlights
                  ? "3 of 3 Focus Slots Full"
                  : `Pin to ${overview.quarter_label} Focus`}
              </button>
            </div>
          </div>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-7">
      {/* Calm Delta-First Momentum Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <div
            className="flex flex-wrap items-center gap-2 text-xs uppercase tracking-widest font-medium mb-1"
            style={{ color: "var(--yw-ink-muted)" }}
          >
            <span>{overview.challenge_title}</span>
            <span>·</span>
            <span style={{ color: "var(--yw-accent)" }}>
              {overview.quarter_label} · {spotlightAreas.length} Focus Areas
            </span>
          </div>
          <h1 className="yw-serif text-3xl sm:text-4xl font-semibold leading-tight">
            Wheel of Life
          </h1>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          {buddyCard && (
            <button
              type="button"
              onClick={() => setShareOpen(true)}
              className="yw-card px-4 py-3 text-xs font-semibold inline-flex items-center gap-2 cursor-pointer transition"
              style={{ color: "var(--yw-ink)" }}
            >
              <Share2 className="w-4 h-4" style={{ color: "var(--yw-accent)" }} />
              <span>Share Progress</span>
            </button>
          )}
          <div className="yw-card px-4 py-3 flex flex-wrap items-center gap-4">
          <div>
            <div
              className="text-[11px] uppercase tracking-wider"
              style={{ color: "var(--yw-ink-muted)" }}
            >
              Momentum · Since Month 1
            </div>
            <div className="flex items-baseline gap-2 mt-0.5">
              <span
                className="yw-serif text-2xl font-semibold yw-tabular"
                style={{
                  color: overview.delta_total >= 0 ? "var(--yw-sage)" : "var(--yw-terracotta)",
                }}
              >
                {overview.delta_total >= 0 ? "+" : ""}
                {fmt(overview.delta_total)} pts
              </span>
              {overview.delta_total > 0 && (
                <span
                  className="text-xs px-2 py-0.5 rounded-full font-medium"
                  style={{ background: "var(--yw-sage-soft)", color: "var(--yw-sage)" }}
                >
                  Up &amp; to the right
                </span>
              )}
            </div>
          </div>
          <div className="h-9 w-px hidden sm:block" style={{ background: "var(--yw-border)" }} />
          <div>
            <div
              className="text-[11px] uppercase tracking-wider"
              style={{ color: "var(--yw-ink-muted)" }}
            >
              Composite
            </div>
            <div className="flex items-baseline gap-1 mt-0.5">
              <span className="yw-serif text-2xl font-semibold yw-tabular">
                {fmt(overview.total_score)}
              </span>
              <span className="text-xs yw-tabular" style={{ color: "var(--yw-ink-faint)" }}>
                / {fmt(overview.max_possible_score)}
              </span>
            </div>
          </div>
          </div>
        </div>
      </div>

      {/* Band 1: Interactive Wheel + Tactile File-Cabinet Index of All 11 Areas */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        <div className="lg:col-span-6 yw-card p-5 sm:p-6 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold">{overview.areas.length} Life Areas</h2>
              <p className="text-xs" style={{ color: "var(--yw-ink-muted)" }}>
                Click any slice or open any folder on the right
              </p>
            </div>
            <label
              className="flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs cursor-pointer select-none"
              style={{ background: "var(--yw-surface-2)", border: "1px solid var(--yw-border)" }}
            >
              <input
                type="checkbox"
                checked={showBaseline}
                onChange={(e) => setShowBaseline(e.target.checked)}
                style={{ accentColor: "var(--yw-terracotta)" }}
              />
              <span>Month 1 baseline</span>
            </label>
          </div>

          <div className="w-full flex justify-center py-1">
            <WheelChart
              areas={overview.areas}
              selectedAreaId={activeArea.id}
              totalScore={overview.total_score}
              showBaseline={showBaseline}
              onSelectArea={selectArea}
            />
          </div>

          <div
            className="flex flex-wrap items-center gap-3 pt-2.5 text-[11px]"
            style={{ borderTop: "1px solid var(--yw-rule-line)", color: "var(--yw-ink-muted)" }}
          >
            <span className="flex items-center gap-1.5">
              <span
                className="w-2.5 h-2.5 rounded-sm inline-block"
                style={{ background: "var(--yw-accent-fill)" }}
              />
              {overview.quarter_label} Focus
            </span>
            <span className="flex items-center gap-1.5">
              <span
                className="w-2.5 h-2.5 rounded-sm inline-block"
                style={{
                  background: "var(--yw-maintain-fill)",
                  border: "1px solid var(--yw-maintain-stroke)",
                }}
              />
              Maintain
            </span>
            <span className="flex items-center gap-1.5">
              <span
                className="w-3 border-t-2 border-dashed inline-block"
                style={{ borderColor: "var(--yw-terracotta)" }}
              />
              Month 1 baseline
            </span>
          </div>
        </div>

        {/* Right: File-Cabinet Index (Pinned Focus Folders + Maintain Folders) */}
        <div className="lg:col-span-6 yw-card p-4 sm:p-5 space-y-4">
          <div
            className="flex items-center justify-between pb-2.5"
            style={{ borderBottom: "1px solid var(--yw-border)" }}
          >
            <div>
              <h2 className="yw-serif text-xl font-semibold">Life Area Cabinet</h2>
              <p className="text-xs" style={{ color: "var(--yw-ink-muted)" }}>
                Open any folder to view its 1-Year Vision or update today&apos;s score
              </p>
            </div>
            <span className="text-xs yw-tabular" style={{ color: "var(--yw-ink-faint)" }}>
              {overview.areas.length} folders
            </span>
          </div>

          <div className="space-y-4 max-h-[500px] overflow-y-auto pr-1">
            {spotlightAreas.length > 0 && (
              <div className="space-y-1.5">
                <div
                  className="text-[10px] uppercase tracking-widest font-semibold px-1"
                  style={{ color: "var(--yw-accent)" }}
                >
                  {overview.quarter_label} Focus ({spotlightAreas.length} of 3)
                </div>
                <div className="space-y-1.5">{spotlightAreas.map(renderFolder)}</div>
              </div>
            )}

            {maintainAreas.length > 0 && (
              <div className="space-y-1.5">
                <div
                  className="text-[10px] uppercase tracking-widest font-semibold px-1"
                  style={{ color: "var(--yw-ink-faint)" }}
                >
                  Maintain ({maintainAreas.length})
                </div>
                <div className="space-y-1.5">{maintainAreas.map(renderFolder)}</div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Band 2: 12-Month Fulfillment Trajectory + Habit -> Wheel Correlations */}
      <div className="yw-card p-5 sm:p-6 space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="yw-serif text-2xl font-semibold">12-Month Fulfillment Trajectory</h2>
            <p className="text-xs mt-0.5" style={{ color: "var(--yw-ink-muted)" }}>
              Composite score across 12 monthly check-ins (0 to {fmt(overview.max_possible_score)}) ·
              click any recorded month to read its reflection
            </p>
          </div>
          <div className="flex items-center gap-4 text-xs" style={{ color: "var(--yw-ink-muted)" }}>
            <span className="flex items-center gap-1.5">
              <span
                className="w-2.5 h-2.5 rounded-full inline-block"
                style={{ background: "var(--yw-accent)" }}
              />
              Recorded
            </span>
            <span className="flex items-center gap-1.5">
              <span
                className="w-3 border-t-2 border-dashed inline-block"
                style={{ borderColor: "var(--yw-terracotta)" }}
              />
              Target pace
            </span>
          </div>
        </div>

        <div className="w-full overflow-x-auto">
          <TrajectoryChart
            ticks={overview.trajectory}
            maxScore={overview.max_possible_score}
            selectedMonthIndex={selectedMonth}
            onSelectMonth={setSelectedMonth}
          />
        </div>

        <div
          className="grid grid-cols-1 md:grid-cols-12 gap-4 pt-3"
          style={{ borderTop: "1px solid var(--yw-rule-line)" }}
        >
          <div className="md:col-span-5 yw-card-soft px-4 py-3">
            <div
              className="text-[11px] uppercase tracking-wider font-semibold"
              style={{ color: "var(--yw-ink-faint)" }}
            >
              {selectedTick.full_label} Reflection
            </div>
            <p className="yw-personal text-sm mt-1 leading-snug">
              {selectedTick.reflection_note || "Upcoming monthly check-in."}
            </p>
          </div>

          <div className="md:col-span-7 flex flex-col justify-center gap-2">
            <div
              className="text-[11px] uppercase tracking-wider font-semibold"
              style={{ color: "var(--yw-ink-faint)" }}
            >
              Cause → Effect · Habit-to-Wheel Correlations
            </div>
            <div className="flex flex-wrap gap-2 text-xs">
              {insights.correlations.length > 0 ? (
                insights.correlations.map((c) => (
                  <span
                    key={c.area_id}
                    className="px-3 py-1.5 rounded-full font-medium"
                    style={{
                      background:
                        c.tone === "positive"
                          ? "var(--yw-sage-soft)"
                          : c.tone === "attention"
                          ? "var(--yw-terracotta-soft)"
                          : "var(--yw-accent-soft)",
                      color:
                        c.tone === "positive"
                          ? "var(--yw-sage)"
                          : c.tone === "attention"
                          ? "var(--yw-terracotta)"
                          : "var(--yw-accent)",
                    }}
                  >
                    {c.text}
                  </span>
                ))
              ) : (
                <span className="text-xs" style={{ color: "var(--yw-ink-muted)" }}>
                  Check off daily routines for a few days to unlock deterministic Habit → Wheel
                  correlations.
                </span>
              )}
            </div>
          </div>
        </div>
      </div>

      {/* Band 3: Quarterly Action Plans (Causal Habits, Milestones & WOOP for Your Focus Areas) */}
      <div className="space-y-3">
        <div className="flex flex-wrap items-baseline justify-between gap-2">
          <div className="flex items-baseline gap-2.5">
            <h2 className="yw-serif text-2xl font-semibold">
              {overview.quarter_label} Action Plans &amp; WOOP
            </h2>
            <span className="text-xs" style={{ color: "var(--yw-ink-muted)" }}>
              What you&apos;re doing consistently to move your focus areas
            </span>
          </div>
        </div>
        <WoopGoalCards goals={goals} onToggleMilestone={handleToggleMilestone} />
      </div>

      {buddyCard && (
        <ShareCardModal
          open={shareOpen}
          onClose={() => setShareOpen(false)}
          buddyCard={buddyCard}
          areas={overview.areas}
        />
      )}
    </div>
  );
}
