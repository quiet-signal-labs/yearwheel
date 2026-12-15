import { useEffect, useState } from "react";
import { Moon, Sun } from "lucide-react";
import { api } from "./api/client";
import { WheelPage } from "./pages/WheelPage";
import { PlannerPage } from "./pages/PlannerPage";
import { CoachPage } from "./pages/CoachPage";
import { SettingsPage } from "./pages/SettingsPage";

type Tab = "wheel" | "planner" | "coach" | "settings";

export function App() {
  const [tab, setTab] = useState<Tab>("wheel");
  const [theme, setTheme] = useState<"light" | "dark">(() => {
    const saved = window.localStorage.getItem("yearwheel-theme");
    return saved === "dark" ? "dark" : "light";
  });
  const [demoMode, setDemoMode] = useState<boolean>(false);
  const [authReady, setAuthReady] = useState<boolean>(false);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    window.localStorage.setItem("yearwheel-theme", theme);
  }, [theme]);

  useEffect(() => {
    async function bootstrap() {
      const hash = window.location.hash;
      if (hash.startsWith("#token=")) {
        const token = decodeURIComponent(hash.slice("#token=".length));
        try {
          await api.exchangeSession(token);
          window.history.replaceState(null, "", window.location.pathname + window.location.search);
        } catch {
          // Invalid token will surface via normal 401 handling
        }
      }
      try {
        const h = await api.getHealth();
        setDemoMode(h.demo_mode);
      } catch {
        // Ignore offline health errors during initial load
      }
      setAuthReady(true);
    }
    void bootstrap();
  }, []);

  return (
    <div className="min-h-screen">
      <header
        className="sticky top-0 z-30 backdrop-blur-md"
        style={{
          background: "color-mix(in srgb, var(--yw-bg) 88%, transparent)",
          borderBottom: "1px solid var(--yw-border)",
        }}
      >
        <div className="max-w-6xl mx-auto px-4 sm:px-7 py-3 flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-6">
            <button
              type="button"
              onClick={() => setTab("wheel")}
              className="flex items-center gap-2.5 text-left cursor-pointer"
            >
              <svg width="26" height="26" viewBox="0 0 26 26" fill="none">
                <circle
                  cx="13"
                  cy="13"
                  r="10.5"
                  stroke="var(--yw-accent)"
                  strokeWidth="1.4"
                  strokeOpacity="0.32"
                />
                <path d="M13 13 L13 3 A10 10 0 0 1 22.3 9.4 Z" fill="var(--yw-accent)" fillOpacity="0.88" />
                <path d="M13 13 L21.4 17.5 A9.5 9.5 0 0 1 7.6 20.8 Z" fill="var(--yw-terracotta)" fillOpacity="0.72" />
                <path d="M13 13 L5.6 17.8 A8.8 8.8 0 0 1 7.2 6.5 Z" fill="var(--yw-sage)" fillOpacity="0.45" />
                <circle cx="13" cy="13" r="2.6" fill="var(--yw-surface)" stroke="var(--yw-accent)" strokeWidth="1.5" />
              </svg>
              <span className="yw-serif text-lg font-semibold leading-none">Yearwheel</span>
            </button>

            <nav className="flex items-center gap-1 text-xs font-medium">
              {(
                [
                  ["wheel", "Wheel of Life"],
                  ["planner", "Daily Planner"],
                  ["coach", "Coach"],
                  ["settings", "Settings"],
                ] as const
              ).map(([key, label]) => (
                <button
                  key={key}
                  type="button"
                  onClick={() => setTab(key)}
                  className="px-3 py-1.5 rounded-full transition cursor-pointer"
                  style={{
                    background: tab === key ? "var(--yw-accent-soft)" : "transparent",
                    color: tab === key ? "var(--yw-accent)" : "var(--yw-ink-muted)",
                  }}
                >
                  {label}
                </button>
              ))}
            </nav>
          </div>

          <div className="flex items-center gap-2 text-xs">
            {demoMode && (
              <span
                className="px-2.5 py-1 rounded-full font-semibold"
                style={{ background: "var(--yw-gold-soft)", color: "var(--yw-ink)", border: "1px solid var(--yw-gold-border)" }}
              >
                Demo Mode
              </span>
            )}
            <button
              type="button"
              onClick={() => setTheme((t) => (t === "light" ? "dark" : "light"))}
              className="px-3 py-1.5 rounded-full font-medium inline-flex items-center gap-1.5 cursor-pointer transition"
              style={{
                background: "var(--yw-surface)",
                border: "1px solid var(--yw-border)",
                color: "var(--yw-ink)",
              }}
            >
              {theme === "light" ? <Moon className="w-3.5 h-3.5" /> : <Sun className="w-3.5 h-3.5" />}
              <span>{theme === "light" ? "Dark" : "Light"}</span>
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-6xl mx-auto px-4 sm:px-7 py-6 sm:py-8">
        {!authReady ? (
          <div className="yw-card p-8 text-sm" style={{ color: "var(--yw-ink-muted)" }}>
            Opening Yearwheel…
          </div>
        ) : (
          <>
            {tab === "wheel" && <WheelPage />}
            {tab === "planner" && <PlannerPage />}
            {tab === "coach" && <CoachPage />}
            {tab === "settings" && <SettingsPage />}
          </>
        )}
      </main>
    </div>
  );
}
