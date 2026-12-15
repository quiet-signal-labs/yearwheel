import type { AreaOverview } from "../../api/client";

interface WheelChartProps {
  areas: AreaOverview[];
  selectedAreaId: string;
  totalScore: number;
  showBaseline: boolean;
  onSelectArea: (areaId: string) => void;
}

function polarToXY(cx: number, cy: number, r: number, deg: number): [number, number] {
  const rad = ((deg - 90) * Math.PI) / 180;
  return [cx + r * Math.cos(rad), cy + r * Math.sin(rad)];
}

function wedgePath(cx: number, cy: number, r: number, a0: number, a1: number): string {
  if (r <= 0.2) return "";
  const [x1, y1] = polarToXY(cx, cy, r, a0);
  const [x2, y2] = polarToXY(cx, cy, r, a1);
  return `M ${cx} ${cy} L ${x1.toFixed(2)} ${y1.toFixed(2)} A ${r.toFixed(2)} ${r.toFixed(2)} 0 0 1 ${x2.toFixed(2)} ${y2.toFixed(2)} Z`;
}

function fmt(n: number): string {
  return n.toFixed(1).replace(/\.0$/, "");
}

function wrapLabel(name: string): string[] {
  if (name.includes(" & ")) {
    return name.replace(" & ", " &\n").split("\n");
  }
  if (name.length > 13 && name.includes(" ")) {
    const words = name.split(" ");
    const mid = Math.ceil(words.length / 2);
    return [words.slice(0, mid).join(" "), words.slice(mid).join(" ")];
  }
  return [name];
}

export function WheelChart({
  areas,
  selectedAreaId,
  totalScore,
  showBaseline,
  onSelectArea,
}: WheelChartProps) {
  const cx = 215;
  const cy = 215;
  const maxR = 132;
  const n = Math.max(areas.length, 1);
  const step = 360 / n;
  const gap = 2.0;

  return (
    <svg viewBox="-26 -6 482 442" className="w-full max-w-[440px] h-auto select-none">
      {[2, 4, 6, 8, 10].map((level) => (
        <circle
          key={level}
          cx={cx}
          cy={cy}
          r={(level / 10) * maxR}
          fill="none"
          stroke="var(--yw-border)"
          strokeWidth={level === 10 ? 1.2 : 0.8}
          strokeDasharray={level === 10 ? undefined : "2 3"}
        />
      ))}

      {areas.map((a, i) => {
        const [sx, sy] = polarToXY(cx, cy, maxR, i * step);
        return (
          <line
            key={`spoke-${a.id}`}
            x1={cx}
            y1={cy}
            x2={sx}
            y2={sy}
            stroke="var(--yw-border)"
            strokeWidth={0.7}
          />
        );
      })}

      {areas.map((a, i) => {
        const a0 = i * step + gap / 2;
        const a1 = (i + 1) * step - gap / 2;
        const rCurr = (a.current_score / 10) * maxR;
        const rBase = (a.baseline_score / 10) * maxR;
        const isSel = a.id === selectedAreaId;
        const [bx1, by1] = polarToXY(cx, cy, rBase, a0);
        const [bx2, by2] = polarToXY(cx, cy, rBase, a1);

        const mid = (i + 0.5) * step;
        const [lx, ly] = polarToXY(cx, cy, maxR + 30, mid);
        const anchor = Math.abs(lx - cx) < 18 ? "middle" : lx > cx ? "start" : "end";
        const lines = wrapLabel(a.name);
        const dy0 = lines.length > 1 ? -5 : 0;

        return (
          <g key={a.id} onClick={() => onSelectArea(a.id)} className="cursor-pointer">
            <path d={wedgePath(cx, cy, maxR, a0, a1)} fill="transparent" />
            <path
              d={wedgePath(cx, cy, rCurr, a0, a1)}
              fill={a.is_spotlight ? "var(--yw-accent-fill)" : "var(--yw-maintain-fill)"}
              fillOpacity={isSel ? 1 : a.is_spotlight ? 0.86 : 0.9}
              stroke={
                isSel
                  ? "var(--yw-ink)"
                  : a.is_spotlight
                  ? "var(--yw-surface)"
                  : "var(--yw-maintain-stroke)"
              }
              strokeWidth={isSel ? 2 : 1}
              className="transition-all duration-150"
            />
            {showBaseline && rBase > 1 && (
              <path
                d={`M ${bx1.toFixed(2)} ${by1.toFixed(2)} A ${rBase.toFixed(2)} ${rBase.toFixed(2)} 0 0 1 ${bx2.toFixed(2)} ${by2.toFixed(2)}`}
                fill="none"
                stroke="var(--yw-terracotta)"
                strokeWidth={2}
                strokeDasharray="3 2"
                pointerEvents="none"
              />
            )}
            {lines.map((line, li) => (
              <text
                key={`${a.id}-ln-${li}`}
                x={lx}
                y={ly + dy0 + li * 11}
                textAnchor={anchor}
                fontSize={9.5}
                fontWeight={isSel || a.is_spotlight ? 700 : 500}
                fill={
                  isSel
                    ? "var(--yw-ink)"
                    : a.is_spotlight
                    ? "var(--yw-accent)"
                    : "var(--yw-ink-muted)"
                }
              >
                {line}
                {li === 0 && a.is_spotlight ? " ★" : ""}
              </text>
            ))}
            <text
              x={lx}
              y={ly + dy0 + lines.length * 11 + 1.5}
              textAnchor={anchor}
              fontSize={10}
              fontWeight={700}
              fill={isSel || a.is_spotlight ? "var(--yw-accent)" : "var(--yw-ink-faint)"}
            >
              {fmt(a.current_score)}
            </text>
          </g>
        );
      })}

      <circle
        cx={cx}
        cy={cy}
        r={22}
        fill="var(--yw-surface)"
        stroke="var(--yw-border-strong)"
        strokeWidth={1}
      />
      <text
        x={cx}
        y={cy + 3.5}
        textAnchor="middle"
        fontSize={11}
        fontWeight={700}
        fill="var(--yw-ink)"
      >
        {totalScore.toFixed(0)}
      </text>
    </svg>
  );
}
