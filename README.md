<div align="center">

# Yearwheel

**The open-source, local-first 1-Year Life Fulfillment & AI Coaching app.**

*Private SQLite on your machine · Runs on your existing Claude, ChatGPT, or Gemini subscription · Zero `.env` files · Grounded in behavioral science*

Built by **Quiet Signal Labs** · MIT Licensed

<br />

<img src="docs/screenshots/wheel-of-life.jpg" alt="Yearwheel — 11-Area Wheel of Life, Life Area Cabinet, and 12-Month Fulfillment Trajectory" width="900" />

</div>

---

Most Wheel of Life tools stop at a static spider chart. **Yearwheel** connects the entire cascade—from honest 11-area self-assessment (`0 → 110`) down to your daily lined-paper promises—and closes the loop with a calm AI life coach on Telegram (text or voice memos) and a local MCP server.

```text
11-Area Wheel of Life (Measure all 11 · Focus on 2–3 per quarter)
        │
        ▼
  1-Year Vision  +  WOOP Action Plans (Main Obstacle + If-Then Trigger)
        │
        ▼
  Daily Lined-Paper Planner  (Flexible Streaks · Monthly Grace Passes · Fresh Start)
        │
        ▼
  Telegram Coach (Text & Voice Memos)  +  Local MCP Server (Claude / Codex / Antigravity)
        │
        ▼
  12-Month Fulfillment Trajectory (0 → 110)  +  Shareable Progress Card PNG
```

## Inside the App

<table>
  <tr>
    <td width="50%" valign="top">
      <strong>Daily Lined-Paper Planner</strong><br />
      <em>Today's Lever, flexible streaks, weekly targets, and Monthly Grace Passes.</em><br /><br />
      <img src="docs/screenshots/daily-planner.jpg" alt="Yearwheel Daily Lined-Paper Planner" />
    </td>
    <td width="50%" valign="top">
      <strong>Unified AI Life Coach</strong><br />
      <em>One calm conversation for onboarding, daily check-ins, and approval cards.</em><br /><br />
      <img src="docs/screenshots/coach.png" alt="Yearwheel Unified AI Life Coach" />
    </td>
  </tr>
  <tr>
    <td colspan="2" valign="top">
      <strong>Zero-<code>.env</code> Settings & OS Keychain</strong><br />
      <em>Auto-detects Claude Code, Codex, and Gemini subscriptions ($0 API bill), guided Telegram pairing, local TTS voice memos, and 1-click MCP setup.</em><br /><br />
      <img src="docs/screenshots/settings.jpg" alt="Yearwheel Settings and OS Keychain Secrets" />
    </td>
  </tr>
</table>

---

## Try the 5-Second Demo (No Setup Needed)

Preview a fictional 6-month journey on an isolated temporary SQLite database (nothing touches your real files):

```bash
git clone https://github.com/quiet-signal-labs/yearwheel.git
cd yearwheel
uv venv --python 3.12 && uv pip install -e .
cd frontend && npm install && npm run build && cd ..
.venv/bin/yearwheel demo
```

---

## Quick Start — Let Your AI Agent Set It Up (Zero `.env` Files)

You don't need to edit config files or touch `.env`. Clone the repo, open your AI coding agent (**Claude Code**, **Codex**, **Gemini CLI**, **Antigravity**, or **Cursor**), and paste:

> **`Set up Yearwheel for me and open the dashboard.`**

The repository's [`CLAUDE.md`](CLAUDE.md) and [`AGENTS.md`](AGENTS.md) turn your agent into a friendly setup guide: it installs dependencies, checks which subscription CLI you're already signed into, starts the local server, and directs you to **Settings** inside the browser for any optional Telegram token (saved straight into your **OS Keychain**—never pasted into chat).

### Or Start Manually
```bash
# Run silently in the background at login (recommended — no open terminal needed)
.venv/bin/yearwheel service install

# Or run in the foreground in a terminal tab
.venv/bin/yearwheel start
```
Open the private `http://127.0.0.1:7420/#token=...` link it prints (on macOS, you can even choose **Safari → File → Add to Dock** to pin Yearwheel like a native app), click **Coach**, and Yearwheel automatically recognizes you as a new user and guides you through a calm WOOP onboarding interview.

---

## Zero Model API Bill (Runs on the Subscription You Already Pay For)

Yearwheel runs its AI coach strictly isolated (empty temporary directory, zero tools, zero transcript leakage) through whichever CLI subscription you already have:

| Provider | How it runs | Extra API bill |
|---|---|---|
| **Claude Code CLI** | `claude -p --safe-mode --tools ""` on Claude Pro / Max | **$0** |
| **Codex CLI** | Isolated temp `CODEX_HOME` (read-only, access-only auth snapshot) on ChatGPT Plus / Pro | **$0** |
| **Gemini CLI** | Isolated headless JSON mode on Google AI / Gemini CLI OAuth | **$0** |
| **Direct API Fallback** | Anthropic / OpenAI / Gemini API keys in OS Keychain (optional, great for 24/7 Docker/Render) | Pay-per-token |

---

## Built on Peer-Reviewed Behavioral Science ([RESEARCH.md](RESEARCH.md))

Every retention and coaching mechanic in Yearwheel is documented with inline `Behavioral Basis:` citations in the codebase:

1. **WOOP Over Empty Positivity** (*Oettingen & Mayer, 2002*; *Wang et al., 2021*; *Gollwitzer & Sheeran, 2006*): Pure positive visioning can lower actual effort; every Quarterly Theme pairs Vision with a **Main Obstacle** and **If-Then Trigger**.
2. **2–3 Quarterly Focus Areas** (*Dalton & Spiller, 2012, JCR*): Measure all 11 areas on the Wheel so nothing silently decays, while pinning **2–3 Focus folders** each quarter to prevent commitment collapse.
3. **Flexible Streaks + Monthly Grace Passes** (*Silverman & Barasch, 2023, JCR*; *Sharif & Shu, 2017, JMR*): Rigid reset-to-zero streaks trigger abandonment after one rough day; **2 Monthly Grace Passes** (Emergency Reserves) preserve streaks and lift adherence.
4. **Mood-Spike Trend Smoothing** (*Schwarz & Clore, 1983*; *Kahneman Peak-End*): Prompts a **30-day** perspective, surfaces a gentle check on sudden ≥ 3.0-point swings (*Log as Today Pulse* vs. *30-Day Shift*), and computes weighted monthly averages on the 12-Month Trajectory.
5. **Adaptive Anti-Fatigue Cadence & Fresh Start Re-Entry** (*Epstein et al.*; *Dai, Milkman & Riis, 2014*; *Deci & Ryan SDT*): Auto-pauses daily Telegram pings after 3 quiet days and returns gently on **Monday or the 1st of the month** with zero guilt walls.
6. **External Accountability & Shareable Progress Card** (*Harkin et al., 2016, Psych. Bull.*; *Matthews*): Telegram check-ins + a 1-click **Share Progress PNG Card** (hiding all private journal prose).
7. **Actionable Dashboard Insights** (*ACM CHI Personal Informatics*): Deterministic 30-day **Habit → Wheel Correlation Chips** and **Today's Lever** bridging your Wheel straight into today's planner.

---

## Telegram Check-Ins & Voice Memos (Zero Webhooks)

1. Create a free bot with **@BotFather** and paste its token into **Dashboard → Settings** (stored in your OS Keychain).
2. Click **Generate Pairing Link** and tap **Start** in Telegram—no ngrok, no webhooks, no public IP.
3. Reply naturally (*"Hit the gym and did my stillness"*) to check off today's tasks immediately (reply `undo` to revert), or tap inline `[✓ Apply]` / `[🛡 Use Grace Pass]` buttons.
4. **Optional Voice Memos:** Toggle native Telegram voice bubbles (`sendVoice`) powered by **free local TTS** by default, with optional upgrades to **OpenAI TTS** or **ElevenLabs** in Settings.

> **Laptop sleeping?** Scheduled check-ins catch up gracefully when your laptop wakes (`6h` daily / `48h` weekly / `7d` monthly). Want 24/7 always-on Telegram even with the lid closed? See [`docs/hosting.md`](docs/hosting.md) for 5-minute Docker or Render deployment using our included [`Dockerfile`](Dockerfile) and [`render.yaml`](render.yaml).

---

## Connect Your AI Agent via MCP

Register Yearwheel's local MCP server in **Claude Desktop**, **Claude Code**, **Codex**, and **Antigravity** in one command (or 1-click in **Settings → Connect Your Agent**):

```bash
.venv/bin/yearwheel connect
```

Then ask your agent *"How is my Wheel of Life trending?"* or *"Check off my morning walk in Yearwheel."* Agents authenticate with a scoped `agent-token` enforced by [`yearwheel/mcp/policy.py`](yearwheel/mcp/policy.py)—they can read progress, log daily tasks, and draft proposals, and can **never** read secrets or modify settings.

---

## CLI Reference

| Command | What it does |
|---|---|
| `yearwheel service install` | Install & start Yearwheel silently in the background at login (macOS `launchd` / Linux `systemd`) |
| `yearwheel service status` | Check background service status, PID, URL, and log file path |
| `yearwheel service restart` | Restart the background service after an update |
| `yearwheel service open` | Open your private authenticated dashboard URL in the browser |
| `yearwheel service uninstall` | Stop and remove the OS background service |
| `yearwheel start` | Run the local authenticated dashboard, Telegram polling loop, and scheduler in the foreground |
| `yearwheel demo` | Boot an isolated fictional 6-month preview database |
| `yearwheel doctor` | Verify Python, SQLite, built UI bundle, and installed subscription CLIs |
| `yearwheel connect [--remove]` | Add (or remove) Yearwheel MCP in Claude Desktop, Claude Code, Codex, and Antigravity |
| `yearwheel mcp` | Run the stdio MCP server (invoked automatically by your agent app) |
| `yearwheel export -o backup.json` | Export all non-secret SQLite data as portable JSON |

---

## Documentation & Governance

- [`SPEC.md`](SPEC.md) — Complete end-to-end engineering specification
- [`RESEARCH.md`](RESEARCH.md) — Full behavioral science & HCI citations
- [`docs/hosting.md`](docs/hosting.md) — Optional 24/7 Docker & Render cloud deployment
- [`SECURITY.md`](SECURITY.md) — Local security & OS Keychain privacy model
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — Dev setup, strict typing, and test standards
- [`LICENSE`](LICENSE) — MIT License
