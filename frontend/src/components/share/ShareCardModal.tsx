import { useEffect, useRef, useState } from "react";
import { Check, Copy, Download, Moon, Sun, X } from "lucide-react";
import type { AreaOverview, BuddyCard } from "../../api/client";

interface ShareCardModalProps {
  open: boolean;
  onClose: () => void;
  buddyCard: BuddyCard;
  areas: AreaOverview[];
}

function fmt(n: number): string {
  return n.toFixed(1).replace(/\.0$/, "");
}

function drawShareCard(
  canvas: HTMLCanvasElement,
  buddyCard: BuddyCard,
  areas: AreaOverview[],
  variant: "light" | "dark"
) {
  const W = 1200;
  const H = 675;
  canvas.width = W;
  canvas.height = H;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;

  const isDark = variant === "dark";
  const bg = isDark ? "#141210" : "#F6F2E9";
  const cardBg = isDark ? "#1E1B17" : "#FFFDF8";
  const border = isDark ? "#322D25" : "#E4DCC9";
  const ink = isDark ? "#F2ECE0" : "#1E1B18";
  const muted = isDark ? "#A59B8C" : "#676056";
  const faint = isDark ? "#6F675B" : "#988F82";
  const accent = isDark ? "#86A2E8" : "#334E88";
  const maintain = isDark ? "rgba(165, 155, 140, 0.22)" : "rgba(122, 133, 156, 0.26)";
  const terracotta = isDark ? "#E48564" : "#C05A3B";
  const sage = isDark ? "#6CC79B" : "#2D7856";
  const sageSoft = isDark ? "rgba(108, 199, 155, 0.16)" : "rgba(45, 120, 86, 0.12)";

  // Background paper fill
  ctx.fillStyle = bg;
  ctx.fillRect(0, 0, W, H);

  // Subtle paper dots
  ctx.fillStyle = isDark ? "rgba(242,236,224,0.035)" : "rgba(30,27,24,0.035)";
  for (let x = 24; x < W; x += 28) {
    for (let y = 24; y < H; y += 28) {
      ctx.beginPath();
      ctx.arc(x, y, 1, 0, Math.PI * 2);
      ctx.fill();
    }
  }

  // Outer Editorial Frame Card
  const pad = 36;
  const r = 28;
  ctx.beginPath();
  ctx.roundRect(pad, pad, W - pad * 2, H - pad * 2, r);
  ctx.fillStyle = cardBg;
  ctx.fill();
  ctx.strokeStyle = border;
  ctx.lineWidth = 2;
  ctx.stroke();

  // Left: Custom 11-Area Wheel of Life
  const cx = 315;
  const cy = 340;
  const maxR = 195;

  // Concentric rings
  [2, 4, 6, 8, 10].forEach((lv) => {
    ctx.beginPath();
    ctx.arc(cx, cy, (lv / 10) * maxR, 0, Math.PI * 2);
    ctx.strokeStyle = border;
    ctx.lineWidth = lv === 10 ? 1.5 : 1;
    ctx.setLineDash(lv === 10 ? [] : [4, 5]);
    ctx.stroke();
  });
  ctx.setLineDash([]);

  const n = Math.max(areas.length, 1);
  const step = (Math.PI * 2) / n;
  const gap = 0.035;

  areas.forEach((a, i) => {
    const a0 = -Math.PI / 2 + i * step + gap / 2;
    const a1 = -Math.PI / 2 + (i + 1) * step - gap / 2;
    const rCurr = (a.current_score / 10) * maxR;
    const rBase = (a.baseline_score / 10) * maxR;

    // Wedge fill
    if (rCurr > 1) {
      ctx.beginPath();
      ctx.moveTo(cx, cy);
      ctx.arc(cx, cy, rCurr, a0, a1);
      ctx.closePath();
      ctx.fillStyle = a.is_spotlight ? accent : maintain;
      ctx.globalAlpha = a.is_spotlight ? 0.88 : 0.9;
      ctx.fill();
      ctx.globalAlpha = 1;
    }

    // Month 1 baseline dashed arc
    if (rBase > 2) {
      ctx.beginPath();
      ctx.arc(cx, cy, rBase, a0, a1);
      ctx.strokeStyle = terracotta;
      ctx.lineWidth = 2.5;
      ctx.setLineDash([5, 4]);
      ctx.stroke();
      ctx.setLineDash([]);
    }
  });

  // Center medallion
  ctx.beginPath();
  ctx.arc(cx, cy, 34, 0, Math.PI * 2);
  ctx.fillStyle = cardBg;
  ctx.fill();
  ctx.strokeStyle = border;
  ctx.lineWidth = 1.5;
  ctx.stroke();

  ctx.fillStyle = ink;
  ctx.font = '700 22px -apple-system, BlinkMacSystemFont, "SF Pro Display", sans-serif';
  ctx.textAlign = "center";
  ctx.textBaseline = "middle";
  ctx.fillText(buddyCard.total_score.toFixed(0), cx, cy + 1);

  // Small caption under wheel
  ctx.fillStyle = faint;
  ctx.font = '500 13px -apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif';
  ctx.fillText("Bold = Quarterly Focus   ·   Dashed = Month 1 Baseline", cx, 578);

  // Vertical Hairline Divider
  ctx.beginPath();
  ctx.moveTo(575, 88);
  ctx.lineTo(575, 588);
  ctx.strokeStyle = border;
  ctx.lineWidth = 1.2;
  ctx.stroke();

  // Right Column: Hero Momentum Stats (Binance-style clean editorial P&L)
  const rx = 626;
  ctx.textAlign = "left";
  ctx.textBaseline = "alphabetic";

  // Top eyebrow
  ctx.fillStyle = muted;
  ctx.font = '600 14px -apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif';
  ctx.fillText(
    `YEARWHEEL  ·  ${buddyCard.week_label.toUpperCase()}  ·  MONTH ${buddyCard.month_index} OF 12`,
    rx,
    114
  );

  // Huge Delta Hero (+23.5 pts)
  const isPositive = buddyCard.delta_total >= 0;
  const deltaText = `${isPositive ? "+" : ""}${fmt(buddyCard.delta_total)} pts`;
  ctx.fillStyle = isPositive ? sage : terracotta;
  ctx.font = '600 76px "Iowan Old Style", Georgia, serif';
  ctx.fillText(deltaText, rx, 206);

  // Subtitle beside/below hero
  ctx.fillStyle = ink;
  ctx.font = '600 22px -apple-system, BlinkMacSystemFont, "SF Pro Display", sans-serif';
  ctx.fillText(
    `${fmt(buddyCard.total_score)} / ${fmt(buddyCard.max_possible_score)} Wheel Score`,
    rx,
    252
  );

  // Weekly consistency pill
  const pillText = `${buddyCard.weekly_consistency_pct}% 7-Day Routine Consistency`;
  ctx.font = '600 15px -apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif';
  const pillW = ctx.measureText(pillText).width + 32;
  ctx.beginPath();
  ctx.roundRect(rx, 274, pillW, 34, 17);
  ctx.fillStyle = sageSoft;
  ctx.fill();
  ctx.fillStyle = sage;
  ctx.fillText(pillText, rx + 16, 296);

  // Spotlight Focus Breakdown
  ctx.fillStyle = faint;
  ctx.font = '600 12px -apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif';
  ctx.fillText("QUARTERLY FOCUS AREAS", rx, 360);

  let rowY = 398;
  buddyCard.spotlights.slice(0, 3).forEach((s) => {
    ctx.fillStyle = ink;
    ctx.font = '600 20px "Iowan Old Style", Georgia, serif';
    ctx.textAlign = "left";
    ctx.fillText(`★  ${s.name}`, rx, rowY);

    const sd = `${s.delta >= 0 ? "+" : ""}${fmt(s.delta)}`;
    ctx.textAlign = "right";
    ctx.fillStyle = s.delta >= 0 ? sage : terracotta;
    ctx.font = '600 18px "SF Mono", ui-monospace, monospace';
    ctx.fillText(`${fmt(s.score)}/10 (${sd})`, W - 82, rowY);

    ctx.beginPath();
    ctx.moveTo(rx, rowY + 18);
    ctx.lineTo(W - 82, rowY + 18);
    ctx.strokeStyle = border;
    ctx.lineWidth = 1;
    ctx.stroke();

    rowY += 54;
  });

  // Footer Brand Mark
  ctx.textAlign = "left";
  ctx.fillStyle = muted;
  ctx.font = '600 16px "Iowan Old Style", Georgia, serif';
  ctx.fillText("Yearwheel", rx, 588);
  ctx.fillStyle = faint;
  ctx.font = '400 13px -apple-system, BlinkMacSystemFont, "SF Pro Text", sans-serif';
  ctx.fillText("·  1-Year Life Fulfillment Challenge  ·  Local-First Open Source", rx + 84, 588);
}

export function ShareCardModal({ open, onClose, buddyCard, areas }: ShareCardModalProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const [variant, setVariant] = useState<"light" | "dark">("dark");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    if (!open || !canvasRef.current) return;
    drawShareCard(canvasRef.current, buddyCard, areas, variant);
  }, [open, buddyCard, areas, variant]);

  if (!open) return null;

  function handleDownload() {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const link = document.createElement("a");
    link.download = `yearwheel-month-${buddyCard.month_index}.png`;
    link.href = canvas.toDataURL("image/png");
    link.click();
  }

  async function handleCopyImage() {
    const canvas = canvasRef.current;
    if (!canvas) return;
    try {
      const blob = await new Promise<Blob | null>((resolve) =>
        canvas.toBlob((b) => resolve(b), "image/png")
      );
      if (blob && "ClipboardItem" in window) {
        await navigator.clipboard.write([new ClipboardItem({ "image/png": blob })]);
        setCopied(true);
        window.setTimeout(() => setCopied(false), 2200);
        return;
      }
      await navigator.clipboard.writeText(buddyCard.share_text);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2200);
    } catch {
      handleDownload();
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4 backdrop-blur-sm"
      style={{ background: "rgba(20, 18, 16, 0.58)" }}
      onClick={onClose}
    >
      <div
        className="yw-card w-full max-w-3xl p-5 sm:p-6 space-y-4"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center justify-between gap-3">
          <div>
            <h2 className="yw-serif text-2xl font-semibold">Share Progress Card</h2>
            <p className="text-xs" style={{ color: "var(--yw-ink-muted)" }}>
              Privacy-safe PNG ready for X, Instagram, or an accountability buddy · 0 private notes
              included
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="p-2 rounded-full cursor-pointer"
            style={{ background: "var(--yw-surface-2)", color: "var(--yw-ink-muted)" }}
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        {/* Rendered 1200x675 Preview Canvas */}
        <div className="rounded-2xl overflow-hidden" style={{ border: "1px solid var(--yw-border)" }}>
          <canvas ref={canvasRef} className="w-full h-auto block" />
        </div>

        {/* Actions */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <button
            type="button"
            onClick={() => setVariant((v) => (v === "dark" ? "light" : "dark"))}
            className="px-3.5 py-2 rounded-full text-xs font-medium inline-flex items-center gap-1.5 cursor-pointer"
            style={{
              background: "var(--yw-surface-2)",
              border: "1px solid var(--yw-border)",
              color: "var(--yw-ink)",
            }}
          >
            {variant === "dark" ? <Sun className="w-3.5 h-3.5" /> : <Moon className="w-3.5 h-3.5" />}
            {variant === "dark" ? "Switch to Paper Light" : "Switch to Evening Dark"}
          </button>

          <div className="flex items-center gap-2 text-xs">
            <button
              type="button"
              onClick={() => void handleCopyImage()}
              className="px-4 py-2 rounded-full font-semibold inline-flex items-center gap-1.5 cursor-pointer"
              style={{
                background: "var(--yw-surface-2)",
                border: "1px solid var(--yw-border)",
                color: "var(--yw-ink)",
              }}
            >
              {copied ? <Check className="w-3.5 h-3.5" /> : <Copy className="w-3.5 h-3.5" />}
              {copied ? "Copied Image ✓" : "Copy Image"}
            </button>
            <button
              type="button"
              onClick={handleDownload}
              className="px-4 py-2 rounded-full font-semibold inline-flex items-center gap-1.5 cursor-pointer"
              style={{ background: "var(--yw-accent)", color: "#FFFDF8" }}
            >
              <Download className="w-3.5 h-3.5" /> Download PNG
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
