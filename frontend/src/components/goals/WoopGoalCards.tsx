import type { QuarterlyGoal } from "../../api/client";

interface WoopGoalCardsProps {
  goals: QuarterlyGoal[];
  onToggleMilestone: (milestoneId: number, completed: boolean) => void;
}

export function WoopGoalCards({ goals, onToggleMilestone }: WoopGoalCardsProps) {
  if (!goals.length) {
    return (
      <div className="yw-card p-6 text-sm" style={{ color: "var(--yw-ink-muted)" }}>
        No quarterly themes yet. Once you complete onboarding or add a Q1 theme, your WOOP plans
        (Obstacle + If-Then triggers) will appear here.
      </div>
    );
  }

  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {goals.map((g) => (
        <div key={g.id} className="yw-card p-5 flex flex-col justify-between gap-4">
          <div className="space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div>
                <h3 className="yw-serif text-lg font-semibold leading-snug">{g.title}</h3>
                {g.area_names.length > 0 && (
                  <div className="text-[11px] mt-0.5" style={{ color: "var(--yw-accent)" }}>
                    {g.area_names.join(" · ")}
                  </div>
                )}
              </div>
              <span
                className="text-xs font-semibold yw-tabular px-2 py-0.5 rounded-full shrink-0"
                style={{ background: "var(--yw-surface-2)", color: "var(--yw-ink-muted)" }}
              >
                {g.completed_count}/{g.total_count}
              </span>
            </div>

            <div className="space-y-2">
              {g.milestones.map((m) => (
                <label
                  key={m.id}
                  className="flex items-start gap-2.5 text-xs cursor-pointer select-none"
                >
                  <input
                    type="checkbox"
                    checked={m.is_completed}
                    onChange={(e) => onToggleMilestone(m.id, e.target.checked)}
                    className="mt-0.5 rounded"
                    style={{ accentColor: "var(--yw-accent)" }}
                  />
                  <span className={`yw-personal text-sm leading-snug ${m.is_completed ? "yw-task-done" : ""}`}>
                    {m.title}
                  </span>
                </label>
              ))}
            </div>
          </div>

          {(g.obstacle || g.if_then_plan) && (
            <div
              className="pt-3 space-y-1.5 text-[11px] leading-snug"
              style={{ borderTop: "1px solid var(--yw-rule-line)" }}
            >
              {g.obstacle && (
                <div>
                  <strong style={{ color: "var(--yw-terracotta)" }}>Obstacle: </strong>
                  <span style={{ color: "var(--yw-ink-muted)" }}>{g.obstacle}</span>
                </div>
              )}
              {g.if_then_plan && (
                <div>
                  <strong style={{ color: "var(--yw-sage)" }}>If-Then: </strong>
                  <span className="yw-personal text-xs">{g.if_then_plan}</span>
                </div>
              )}
            </div>
          )}
        </div>
      ))}
    </div>
  );
}
