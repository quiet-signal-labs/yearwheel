# Yearwheel — Behavioral Science & Retention Research

> **Purpose:** Ground Yearwheel's product mechanics, AI coaching prompts, and UI information architecture in peer-reviewed behavioral economics, psychology, and Human-Computer Interaction (HCI) research—specifically targeting the two hardest problems in personal-growth apps: **long-term drop-off** and **actionable data display**.

---

## Executive Summary: 7 Evidence-Backed Changes That Lift Completion & Retention

| # | Common Trap (Default App Design) | What the Research Shows | Concrete Yearwheel Upgrade |
|---|---|---|---|
| **1** | **Positive Visioning Alone** (*"2027 Vision"*) | Pure positive fantasizing lowers systolic blood pressure and **reduces actual effort** (*Oettingen & Mayer, 2002*). Pairing Vision with **Obstacle + If-Then Plan (WOOP)** reverses it ($g = 0.34$ across 21 studies; If-Then plans $d \approx 0.65$). | Add **Main Obstacle** + **If-Then Trigger** to every Quarterly Theme (and onboarding interview). |
| **2** | **Chasing All 11 Areas at Once** | Planning multiple goals simultaneously makes cumulative burden salient and **undercuts commitment** (*Dalton & Spiller, 2012, JCR*), unless framed as a manageable focus set. | **Measure all 11** on the Wheel, but pick **2–3 Quarterly Spotlight Areas**; keep the other 8–9 on *Maintain*. |
| **3** | **Brittle Reset-to-Zero Streaks** | One broken streak drops engagement **lower than never tracking at all** (*Silverman & Barasch, 2023, JCR*). Adding **Emergency Reserves** ("slack with a cost") boosts adherence days by **~40%** (*Sharif & Shu, 2017, JMR*); Duolingo's Streak Freeze helped cut monthly churn **47% → 28%**, and hitting a **7-day streak makes return 2.4× more likely**. | **Flexible Streaks + 2 Monthly Grace Passes** (Emergency Reserves) + weekly targets (`4 of 7 days`) + celebrate the Day-7 anchor. |
| **4** | **Silent Solo Tracking** | Monitoring progress boosts attainment ($d = 0.40$, 138 studies, $N = 19,951$), physically recording beats mental tracking ($d = 0.43$ vs $0.29$), and **reporting to someone/something external more than doubles the effect** ($d \approx 0.47\text{–}0.55$ vs $0.19$ private) (*Harkin et al., 2016*). Weekly progress reports hit **76% vs. 43% (+33 pts)** (*Matthews*). | Make the **Weekly Progress Report** (Telegram coach + optional 1-click **Shareable Buddy Snapshot**) the core accountability anchor. |
| **5** | **Guilt Walls After Missing Days** | Lapsing is normal in real life (*Epstein et al., Lived Informatics Model*); shame/red missed-day walls trigger permanent abandonment. **Fresh Start landmarks** drive **+33.4% gym visits / +62.9% goal commitments on Mondays** and **+14.4% / +23.6% on the 1st of the month** (*Dai, Milkman & Riis, 2014*). | **Adaptive Downshift + Fresh Start Re-entry:** If silent 4+ days, pause daily pings and reopen cleanly on Monday or the 1st with zero guilt. |
| **6** | **Controlling / Nagging Coach Prompts** | High-frequency fixed reminders cause Week-2 notification fatigue; controlling language (*"You missed / You must"*) triggers psychological reactance (*Self-Determination Theory, Deci & Ryan*). Autonomy-supportive choice framing sustains working alliance. | Coach always offers **2 concrete low-friction choices** (e.g., *"10-min mini version tonight, or spend a Grace Pass?"*) and lets users tune cadence. |
| **7** | **Passive "Scoreboard" Dashboards** | ACM CHI personal informatics studies show raw charts fail unless they answer **3 questions**: *1) Cause → Effect across domains, 2) Personal momentum vs. baseline, 3) What to do next right now.* | Redesign Dashboard around **Delta-First Momentum** (`+X pts since Month 1`), **Habit → Wheel Correlations**, and **Next Action** right beside low scores. |

---

## Detailed Findings & Product Implications

### 1. Why "2027 Vision" Alone Can Backfire — And How WOOP Fixes It
- **Studies:** Oettingen & Mayer (2002); Wang et al. (2021) meta-analysis of Mental Contrasting with Implementation Intentions (MCII / WOOP, 21 studies, $N > 15,000$, $g = 0.34$); Gollwitzer & Sheeran (2006) meta-analysis of Implementation Intentions ($d \approx 0.65$).
- **Mechanism:** Vividly imagining an ideal future ("I have a 10/10 body and $1M business") tricks the brain into premature satisfaction—measurably dropping physiological energization and effort. Contrasting that Vision directly against the **primary internal obstacle** ("I skip workouts when work runs past 5 PM") and binding it to an **If-Then plan** ("If it's 5 PM and I'm still at my desk, then I close my laptop and do 15 minutes at the gym") creates an automatic mental cue.
- **Design Implication for Yearwheel:**
  - Keep the **1-Year Vision** panel (users love the emotional North Star), **but pair every Quarterly Theme with two micro-fields**:
    - **Likely Obstacle:** 1 sentence naming what usually derails this theme.
    - **If-Then Plan:** `When [trigger], I will [tiny action].`
  - During the **Onboarding Interview**, the AI coach naturally uses the 4-step **WOOP** sequence instead of open-ended daydreaming.

---

### 2. Preventing Overwhelm: The 11-Area Focus Paradox
- **Study:** Dalton & Spiller (2012), *"Too Much of a Good Thing: The Benefits of Implementation Intentions Depend on the Number of Goals,"* *Journal of Consumer Research*, 39(3), 600–614.
- **Mechanism:** Making concrete daily plans for many goals at once exposes resource conflicts and makes total effort feel crushing—causing commitment to collapse. When the active set is framed as **manageable**, implementation intentions regain their full power.
- **Design Implication for Yearwheel:**
  - **Measure Broadly (All 11 Areas):** Monthly Wheel check-ins still rate all 11 areas so nothing silently decays and the `0–110` trajectory stays holistic.
  - **Act Narrowly (2–3 Spotlight Areas per Quarter):** At the start of each quarter, the user picks **2–3 Spotlight Areas** (e.g., *Health*, *Love & Romance*, *Self-Worth*).
  - On the Wheel UI, Spotlight slices are rendered in full accent color while *Maintain* slices render in a calmer muted tint. The Daily Planner defaults to 3–6 high-leverage daily items tied to those Spotlight areas rather than 15 chores.

---

### 3. Fixing the #1 Retention Killer: Broken Streaks & Emergency Reserves
- **Studies:**
  - **Silverman & Barasch (2023)**, *"On or Off Track: How (Broken) Streaks Affect Consumer Decisions,"* *Journal of Consumer Research*: An intact streak becomes a strong motivator, but **breaking it drops subsequent engagement below having never tracked at all**—especially when users blame themselves. Offering a **repair** mechanism sharply softens the drop.
  - **Sharif & Shu (2017)**, *"The Benefits of Emergency Reserves: Greater Preference and Persistence for Goals That Have Slack with a Cost,"* *Journal of Marketing Research*: Giving people a rigid goal paired with a tiny pool of "emergency skip passes" (slack with a perceived cost) produced roughly a **~40% increase in goal-adherence days**. People work *harder* to avoid spending a pass—and don't quit when life inevitably intervenes.
  - **Duolingo Empirical Retention Data:** Users who reach a **7-day streak** are **2.4× more likely** to return the next day; introducing **Streak Freeze / repair** mechanics alongside optimized reminders helped reduce monthly churn from **47% to 28%**.
- **Design Implication for Yearwheel:**
  - **Monthly Grace Passes (Emergency Reserves):** Every user starts each month with **2 Grace Passes** (configurable). Missing a routine day lets you spend a Grace Pass (in the UI or via Telegram tap) to preserve momentum—without resetting your streak to zero.
  - **Weekly Cadence Support:** Support `X of 7 days` routines (e.g., *"Gym 4x/week"*) so rest days never look like broken streaks.
  - **First-7-Day Onboarding Arc:** Celebrate the **7-Day Momentum Milestone** explicitly—both in the Dashboard and via a celebratory Telegram check-in/voice memo.

---

### 4. Why Reporting & Accountability Beat Solo Dashboards
- **Studies:**
  - **Harkin et al. (2016)**, *Psychological Bulletin*, 142(2), 198–229 (meta-analysis of 138 randomized studies, $N = 19,951$): Prompted progress monitoring produces **$d_+ = 0.40$** on goal attainment. Physically recording beats mental tracking ($d = 0.43$ vs. $0.29$), and **reporting outcomes externally** ($d \approx 0.47\text{–}0.55$) more than doubles private silent monitoring ($d \approx 0.19$).
  - **Matthews (Dominican University, $N = 267$):** Participants who wrote goals, made action commitments, and sent **weekly progress reports** achieved a **76% success rate** versus **43%** for unrecorded private goals (**+33 percentage points**).
- **Design Implication for Yearwheel:**
  - **Telegram Coach = Always-There External Witness:** Even for solo private users, replying to an external conversational agent turns silent private tracking into active recorded reporting.
  - **Optional "Weekly Buddy Card" (Zero-Cloud Privacy Preserved):** Add a 1-click **"Copy/Export Weekly Check-In Card"** button that generates a clean, optional summary (e.g., *only* Spotlight areas + weekly habit consistency—hiding private journal notes) users can text to a real friend or accountability partner on Sundays.

---

### 5. Designing for Lapses, Notification Fatigue & Fresh Starts
- **Studies:**
  - **Epstein et al. (UbiComp / CHI)**, *A Lived Informatics Model of Personal Informatics* & *Beyond Abandonment*: Lapsing is an expected part of normal life (travel, illness, busy weeks), not moral failure. Apps that punish returning users with red overdue backlogs drive permanent abandonment.
  - **Dai, Milkman & Riis (2014)**, *"The Fresh Start Effect,"* *Management Science*: Temporal landmarks separate the "old self" from a fresh mental accounting period—driving **+33.4% gym visits** and **+62.9% goal commitments on Mondays**, and **+14.4% gym visits / +23.6% commitments on the 1st of the month**.
  - **Self-Determination Theory (Deci & Ryan) & Digital Coaching Meta-Analyses:** Fixed multi-daily pings cause Week-2 notification fatigue; controlling/guilt language triggers reactance. Autonomy-supportive messaging (warmth + choice + zero shame) preserves long-term retention.
- **Design Implication for Yearwheel:**
  - **Adaptive Cadence (Anti-Nagging Engine):** If a user ignores 3 consecutive daily Telegram prompts, Yearwheel automatically downshifts to **Weekly Sunday/Monday Fresh Start** mode and sends one low-pressure message: *"Looks like a packed week—I'll pause daily pings so I'm not noise. Reply anytime or we'll reset cleanly Monday morning."*
  - **Fresh Start Re-Entry Screen:** Returning after 4+ quiet days opens a calm **"Fresh Start"** card instead of a red missed-task backlog—letting the user sweep stale items in one click and pick 1 win for today.
  - **Voice Memo Tone Rule:** Even in *Direct Accountability* mode, voice memos end with **autonomy + a concrete micro-choice** (never scolding).

---

### 6. What Users Actually Want to See on the Dashboard (UI & Data Viz)
- **Studies:** ACM CHI Personal Informatics & Personal Visualization literature (*self-improvement hypothesis* critiques, self-compassionate visualization design, Theory of Planned Behavior dashboard guidance).
- **The 3 Core Questions Every Screen Must Answer:**
  1. **"Am I moving in the right direction relative to *my* baseline?"**
     - *Pitfall:* Showing `42 / 110` in giant numbers on Month 1 feels like a failing `38%` grade.
     - *Fix:* Lead with **Momentum & Delta** (`+12.5 pts since Month 1`, baseline ghost ring on the Wheel, smooth upward 12-month curve), with `X / 110` cleanly contextualized beside it.
  2. **"How do my daily habits actually move my Wheel?" (Cross-Domain Correlation)**
     - *Pitfall:* Wheel of Life and Daily Planner feel like two disconnected apps.
     - *Fix:* Surface **Cause → Effect Insight Chips** computed deterministically from SQLite (e.g., *"Your 3 Health routines hit 82% this month → Health rose 4.0 → 6.5"*), plus clicking any Wheel slice shows its linked Quarterly Theme, If-Then Plan, and active Daily Routines right beside it!
  3. **"What is the single most impactful thing I can do *today*?"**
     - *Pitfall:* Pretty charts with no bridge to action.
     - *Fix:* Put a compact **"Today's Lever"** banner / focus strip bridging the Wheel directly into today's 1–3 highest-impact Spotlight actions.

---

### 7. Smoothing High-Variance Mood Spikes (Recency & Peak-End Bias)
- **Studies:** Schwarz & Clore (1983), *"Mood, Misattribution, and Judgments of Well-Being,"* *Journal of Personality and Social Psychology* (demonstrated that transient bad mood—even rainy weather—measurably drags down overall life-satisfaction ratings unless respondents anchor to a wider timeframe); Kahneman (1999) **Peak-End Rule** (one vivid emotional peak or trough disproportionately hijacks retrospective ratings).
- **Design Implication for Yearwheel:**
  - **30-Day Timeframe Anchor:** Prompt users to rate how an area felt *"over the past 30 days as a whole"* rather than just right this minute.
  - **Weighted Monthly Trend Smoothing:** Official `baseline`/`monthly` check-ins carry weight `2.0`, standard `manual` updates carry `1.0`, and single-day `pulse` spikes carry `0.5` when computing each monthly tick on the 12-Month Trajectory—preserving honest raw logs without letting a single breakup day (`0`) or bonus day (`10`) whipsaw the 1-year arc.
  - **Gentle Big-Swing Check ($\ge 3.0$ points):** When a user drags a score by `3.0+` points in one move, surface a calm 1-line choice (*"Log as Today Pulse (smoothed)"* vs. *"Confirm 30-Day Shift"*) without ever blocking emotional honesty.

---

## Recommended Next Step

Before running Mobbin UI design passes on the individual screens, confirm which of these 7 behavioral upgrades you want baked into Yearwheel v1 so every Mobbin layout decision is designed around the **right** elements from day one:
1. **WOOP Micro-Fields** (Obstacle + If-Then Plan) on Quarterly Themes
2. **2–3 Quarterly Spotlight Areas** visually highlighted on the 11-area Wheel
3. **Flexible Streaks + 2 Monthly Grace Passes (Emergency Reserves)** + weekly `X of 7` routines
4. **Adaptive Anti-Fatigue Cadence + Monday/1st Fresh Start Re-Entry** (zero guilt walls)
5. **Autonomy-Supportive Coach & Voice Memo Framing** (choice-based nudges)
6. **Delta-First Momentum + Habit → Wheel Correlation Insights** on the Dashboard
7. **Optional 1-Click "Share Weekly Buddy Card"** (local-only text/image export, zero cloud)
