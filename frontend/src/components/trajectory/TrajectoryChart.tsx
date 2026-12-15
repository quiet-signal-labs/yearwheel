import type { TrajectoryTick } from "../../api/client";

interface TrajectoryChartProps {
  ticks: TrajectoryTick[];
  maxScore: number;
  selectedMonthIndex: number;
  onSelectMonth: (monthIndex: number) => void;
}

function fmt(n: number): string {
  return n.toFixed(1).replace(/\.0$/, "");
}

export function TrajectoryChart({
  ticks,
  maxScore,
  selectedMonthIndex,
  onSelectMonth,
}: TrajectoryChartProps) {
  const W = 840;
  const H = 225;
  const padL = 44;
  const padR = 26;
  const padT = 22;
  const padB = 34;
  const plotW = W - padL - padR;
  const plotH = H - padT - padB;
  const safeMax = Math.max(maxScore, 10);

  const xOf = (idx: number) => padL + (idx / Math.max(ticks.length - 1, 1)) * plotW;
  const yOf = (val: number) => padT + plotH - (val / safeMax) * plotH;

  const recorded = ticks
    .map((t, i) => (t.score !== null ? { ...t, i, x: xOf(i), y: yOf(t.score), val: t.score } : null))
    .filter((p): p is NonNullable<typeof p> => p !== null);

  let linePath = "";
  let areaPath = "";
  if (recorded.length >= 2) {
    linePath = `M ${recorded[0].x.toFixed(1)} ${recorded[0].y.toFixed(1)}`;
    for (let k = 0; k < recorded.length - 1; k++) {
      const p0 = recorded[k];
      const p1 = recorded[k + 1];
      const mx = (p0.x + p1.x) / 2;
      linePath += ` C ${mx.toFixed(1)} ${p0.y.toFixed(1)}, ${mx.toFixed(1)} ${p1.y.toFixed(1)}, ${p1.x.toFixed(1)} ${p1.y.toFixed(1)}`;
    }
    const last = recorded[recorded.length - 1];
    areaPath = `${linePath} L ${last.x.toFixed(1)} ${yOf(0).toFixed(1)} L ${recorded[0].x.toFixed(1)} ${yOf(0).toFixed(1)} Z`;
  }

  const targetVal = Math.round(safeMax * 0.84);
  const lastRecorded = recorded[recorded.length - 1];
  const gridLevels = [0, Math.round(safeMax * 0.27), Math.round(safeMax * 0.55), Math.round(safeMax * 0.82), Math.round(safeMax)];

  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full min-w-[540px] h-auto select-none">
      <defs>
        <linearGradient id="ywTrajGrad" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="var(--yw-accent)" stopOpacity="0.24" />
          <stop offset="100%" stopColor="var(--yw-accent)" stopOpacity="0.01" />
        </linearGradient>
      </defs>

      {gridLevels.map((v) => {
        const y = yOf(v);
        return (
          <g key={v}>
            <line
              x1={padL}
              y1={y}
              x2={W - padR}
              y2={y}
              stroke="var(--yw-border)"
              strokeWidth={1}
              strokeDasharray={v === 0 ? undefined : "3 4"}
            />
            <text x={padL - 10} y={y + 3.5} textAnchor="end" fontSize={10} fill="var(--yw-ink-faint)">
              {v}
            </text>
          </g>
        );
      })}

      {lastRecorded && lastRecorded.month_index < 12 && (
        <g>
          <line
            x1={lastRecorded.x}
            y1={lastRecorded.y}
            x2={xOf(ticks.length - 1)}
            y2={yOf(targetVal)}
            stroke="var(--yw-terracotta)"
            strokeWidth={1.8}
            strokeDasharray="5 5"
            opacity={0.72}
          />
          <circle
            cx={xOf(ticks.length - 1)}
            cy={yOf(targetVal)}
            r={4.5}
            fill="var(--yw-surface)"
            stroke="var(--yw-terracotta)"
            strokeWidth={1.8}
            strokeDasharray="2 2"
          />
          <text
            x={xOf(ticks.length - 1) - 8}
            y={yOf(targetVal) - 10}
            textAnchor="end"
            fontSize={10}
            fontWeight={600}
            fill="var(--yw-terracotta)"
          >
            Target pace: {targetVal}
          </text>
        </g>
      )}

      {areaPath && <path d={areaPath} fill="url(#ywTrajGrad)" />}
      {linePath && (
        <path
          d={linePath}
          fill="none"
          stroke="var(--yw-accent)"
          strokeWidth={2.6}
          strokeLinecap="round"
        />
      )}

      {recorded.map((p) => {
        const isSel = p.month_index === selectedMonthIndex;
        return (
          <g key={p.month_index} onClick={() => onSelectMonth(p.month_index)} className="cursor-pointer">
            {isSel && <circle cx={p.x} cy={p.y} r={10} fill="var(--yw-accent-soft)" />}
            <circle
              cx={p.x}
              cy={p.y}
              r={isSel ? 5.5 : 4.2}
              fill="var(--yw-surface)"
              stroke="var(--yw-accent)"
              strokeWidth={2.4}
            />
            <text
              x={p.x}
              y={p.y - 12}
              textAnchor="middle"
              fontSize={10.5}
              fontWeight={isSel ? 700 : 500}
              fill={isSel ? "var(--yw-accent)" : "var(--yw-ink-muted)"}
            >
              {fmt(p.val)}
            </text>
          </g>
        );
      })}

      {ticks.map((t, i) => (
        <text
          key={t.month_index}
          x={xOf(i)}
          y={H - 10}
          textAnchor="middle"
          fontSize={10.5}
          fontWeight={t.month_index === selectedMonthIndex ? 700 : 500}
          fill={t.month_index === selectedMonthIndex ? "var(--yw-ink)" : "var(--yw-ink-faint)"}
          className="cursor-pointer"
          onClick={() => onSelectMonth(t.month_index)}
        >
          {t.label}
        </text>
      ))}
    </svg>
  );
}
