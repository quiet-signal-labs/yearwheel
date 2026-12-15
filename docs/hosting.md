# Optional 24/7 Cloud Hosting Guide

Yearwheel is designed to run **locally on your laptop** with zero cloud infrastructure and zero API bills. Because a laptop sleeps when you close the lid, scheduled Telegram check-ins pause while asleep and gracefully catch up when your laptop wakes.

If you want **24/7 always-on Telegram check-ins and voice memos** even when your laptop is closed, you can deploy Yearwheel to any container host with a persistent disk (so your SQLite database survives restarts) in ~5 minutes.

## Important Differences in Cloud Mode
1. **Use Direct API Keys instead of Local Subscription CLIs:** Interactive OAuth CLIs (`claude login`, `codex login`) are built for personal laptops. On a cloud server, set one provider API key via your host's Secrets/Environment panel (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, or `GEMINI_API_KEY`) plus `YEARWHEEL_TELEGRAM_TOKEN`, then select that API provider inside **Settings**.
2. **Persistent Disk for SQLite:** Mount a persistent volume at `/data` and keep `YEARWHEEL_HOME=/data`.
3. **Dashboard Authentication:** On first boot, Yearwheel prints your private 256-bit `dashboard-token` link to server logs (`data/dashboard-token`). Bookmark it privately and never share it publicly.

## Option 1: Render (Using Included `render.yaml`)
1. Fork this repository to your GitHub account.
2. In Render, click **New → Blueprint** and select your fork.
3. Paste `YEARWHEEL_TELEGRAM_TOKEN` and one AI API key (`ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, or `GEMINI_API_KEY`) when prompted.
4. Deploy—Render automatically attaches a 1 GB persistent disk at `/data`.

## Option 2: Docker Compose (VPS / Home Server / Mac Mini)
```bash
git clone https://github.com/quiet-signal-labs/yearwheel.git
cd yearwheel
docker compose up -d --build
```
Check logs once for your private dashboard URL:
```bash
docker compose logs yearwheel | grep "Open your private dashboard"
```
