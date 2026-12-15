"""Wheel of Life, Quarterly Spotlights, and 12-Month Trajectory domain service.

Behavioral Basis (see RESEARCH.md):
- Quarterly Spotlight Focus (§2): Measuring all 11 life areas preserves holistic
  awareness, while capping active quarterly focus to 2-3 Spotlight Areas prevents
  multi-goal commitment collapse (Dalton & Spiller, 2012, Journal of Consumer Research).
- Delta-First Momentum Framing (§6): Leading with personal upward change from Month 1
  baseline (+X pts) rather than an abstract deficit reduces Day-1 discouragement
  (ACM CHI Personal Informatics literature).
- Mood-Congruence & Peak-End Smoothing (§7): Transient single-day highs/lows
  distort overall life-satisfaction ratings (Schwarz & Clore, 1983; Kahneman, 1999).
  Monthly trajectory ticks compute a weighted mean across snapshots in that month
  (official monthly/baseline weight 2.0, manual 1.0, single-day pulse 0.5) so honest
  raw logs are preserved without whipsawing the 1-year trend.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date

from yearwheel.config import MAX_SPOTLIGHT_AREAS, local_today, quarter_label_for
from yearwheel.storage.repositories import areas as areas_repo
from yearwheel.storage.repositories import settings as settings_repo
from yearwheel.storage.repositories import wheel as wheel_repo

MONTH_SHORT_NAMES = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)
MONTH_FULL_NAMES = (
    "January",
    "February",
    "March",
    "April",
    "May",
    "June",
    "July",
    "August",
    "September",
    "October",
    "November",
    "December",
)


@dataclass(frozen=True)
class AreaOverview:
    id: str
    name: str
    description: str
    sort_order: int
    current_score: float
    baseline_score: float
    delta: float
    is_spotlight: bool
    vision: str


@dataclass(frozen=True)
class TrajectoryTick:
    month_index: int
    label: str
    full_label: str
    year: int
    snapshot_id: int | None
    recorded_date: str | None
    score: float | None
    reflection_note: str
    is_current: bool


@dataclass(frozen=True)
class WheelOverview:
    challenge_title: str
    challenge_start: str
    quarter_label: str
    current_month_index: int
    total_score: float
    baseline_total: float
    delta_total: float
    max_possible_score: float
    spotlight_area_ids: list[str]
    areas: list[AreaOverview]
    trajectory: list[TrajectoryTick]


def validate_score(score: float) -> float:
    """Validate a Wheel of Life score (0.0 to 10.0 in 0.5 increments)."""
    if score < 0.0 or score > 10.0:
        raise ValueError("Score must be between 0.0 and 10.0.")
    rounded = round(score * 2.0) / 2.0
    if abs(score - rounded) > 1e-6:
        raise ValueError("Score must be in 0.5 increments (e.g. 6.0, 6.5, 7.0).")
    return rounded


def _add_months(anchor: date, offset: int) -> tuple[int, int]:
    """Return (year, month) for ``anchor`` + ``offset`` calendar months."""
    zero_based = (anchor.month - 1) + offset
    year = anchor.year + (zero_based // 12)
    month = (zero_based % 12) + 1
    return year, month


def _month_index_for(challenge_start: date, target: date) -> int:
    months = (target.year - challenge_start.year) * 12 + (target.month - challenge_start.month) + 1
    return max(1, min(12, months))


def get_wheel_overview(conn: sqlite3.Connection, *, today: date | None = None) -> WheelOverview:
    """Assemble the complete deterministic Wheel of Life + 12-Month Trajectory view."""
    profile = settings_repo.get_profile(conn)
    ref_today = today or local_today(profile.timezone)
    challenge_start = date.fromisoformat(profile.challenge_start)
    quarter_label = quarter_label_for(ref_today)
    current_month_index = _month_index_for(challenge_start, ref_today)

    active_areas = areas_repo.list_life_areas(conn)
    visions = areas_repo.get_current_visions(conn)
    spotlights = wheel_repo.list_spotlights(conn, quarter_label)
    spotlight_set = set(spotlights)
    snapshots = wheel_repo.list_snapshots(conn)

    baseline_snap = next(
        (s for s in snapshots if s.kind == "baseline"), snapshots[0] if snapshots else None
    )
    latest_snap = snapshots[-1] if snapshots else None

    area_views: list[AreaOverview] = []
    for area in active_areas:
        curr = latest_snap.scores.get(area.id, 5.0) if latest_snap else 5.0
        base = baseline_snap.scores.get(area.id, curr) if baseline_snap else curr
        vision_entry = visions.get(area.id)
        area_views.append(
            AreaOverview(
                id=area.id,
                name=area.name,
                description=area.description,
                sort_order=area.sort_order,
                current_score=curr,
                baseline_score=base,
                delta=round(curr - base, 2),
                is_spotlight=area.id in spotlight_set,
                vision=vision_entry.statement if vision_entry else "",
            )
        )

    max_possible = round(len(active_areas) * 10.0, 2)
    total_score = round(sum(a.current_score for a in area_views), 2)
    baseline_total = round(sum(a.baseline_score for a in area_views), 2)
    delta_total = round(total_score - baseline_total, 2)

    # Group snapshots by challenge month (1..12) and compute weighted monthly smoothing
    # (Schwarz & Clore, 1983; Kahneman, 1999) so a single rough or euphoric day does not
    # whipsaw the 12-month trajectory.
    kind_weights = {"baseline": 2.0, "monthly": 2.0, "weekly": 1.0, "manual": 1.0, "pulse": 0.5}
    snaps_by_month: dict[int, list[wheel_repo.SnapshotRecord]] = {}
    for snap in snapshots:
        m_idx: int | None = None
        if snap.month_index is not None and 1 <= snap.month_index <= 12:
            m_idx = snap.month_index
        elif snap.kind == "baseline":
            m_idx = 1
        if m_idx is not None:
            snaps_by_month.setdefault(m_idx, []).append(snap)

    trajectory: list[TrajectoryTick] = []
    for idx in range(1, 13):
        yr, mo = _add_months(challenge_start, idx - 1)
        month_snaps = snaps_by_month.get(idx, [])
        if month_snaps:
            weighted_sum = sum(s.total_score * kind_weights.get(s.kind, 1.0) for s in month_snaps)
            weight_total = sum(kind_weights.get(s.kind, 1.0) for s in month_snaps)
            smoothed_score: float | None = round(weighted_sum / weight_total, 1)
            rep = month_snaps[-1]
            note = next((s.reflection_note for s in reversed(month_snaps) if s.reflection_note), "")
        else:
            smoothed_score = None
            rep = None
            note = ""

        trajectory.append(
            TrajectoryTick(
                month_index=idx,
                label=MONTH_SHORT_NAMES[mo - 1],
                full_label=f"{MONTH_FULL_NAMES[mo - 1]} {yr}",
                year=yr,
                snapshot_id=rep.id if rep else None,
                recorded_date=rep.recorded_date if rep else None,
                score=smoothed_score,
                reflection_note=note,
                is_current=idx == current_month_index,
            )
        )

    return WheelOverview(
        challenge_title=profile.challenge_title,
        challenge_start=profile.challenge_start,
        quarter_label=quarter_label,
        current_month_index=current_month_index,
        total_score=total_score,
        baseline_total=baseline_total,
        delta_total=delta_total,
        max_possible_score=max_possible,
        spotlight_area_ids=spotlights,
        areas=area_views,
        trajectory=trajectory,
    )


def update_area_score(
    conn: sqlite3.Connection,
    *,
    area_id: str,
    score: float,
    kind: str = "manual",
    today: date | None = None,
) -> WheelOverview:
    """Record or update an area's score for ``today`` without mutating past dates.

    - ``kind="manual"`` represents a genuine 30-day shift (weight 1.0 on monthly trend).
    - ``kind="pulse"`` records an honest single-day mood spike (weight 0.5 on monthly
      trend so a breakup day or bonus day does not whipsaw the 1-year curve).
    - If a snapshot of the same kind already exists for ``today``, updates it in place;
      otherwise creates a new snapshot carrying forward all other areas so past months
      remain immutable.
    """
    valid_score = validate_score(score)
    if kind not in ("manual", "pulse", "monthly"):
        raise ValueError(f"Unsupported snapshot kind: {kind!r}")
    active_areas = areas_repo.list_life_areas(conn)
    valid_ids = {a.id for a in active_areas}
    if area_id not in valid_ids:
        raise ValueError(f"Unknown life area: {area_id!r}")

    profile = settings_repo.get_profile(conn)
    ref_today = today or local_today(profile.timezone)
    today_str = ref_today.isoformat()
    challenge_start = date.fromisoformat(profile.challenge_start)
    curr_month_idx = _month_index_for(challenge_start, ref_today)
    snapshots = wheel_repo.list_snapshots(conn)

    if not snapshots:
        initial = {a.id: 5.0 for a in active_areas}
        initial[area_id] = valid_score
        wheel_repo.create_snapshot(
            conn,
            recorded_date=today_str,
            month_index=1,
            kind="baseline",
            scores=initial,
            max_possible_score=round(len(active_areas) * 10.0, 2),
            reflection_note="Initial Month 1 baseline.",
        )
    elif snapshots[-1].recorded_date == today_str and (
        snapshots[-1].kind == kind
        or (snapshots[-1].kind in ("baseline", "monthly") and kind == "manual")
    ):
        wheel_repo.update_snapshot_score(
            conn, snapshot_id=snapshots[-1].id, area_id=area_id, score=valid_score
        )
    else:
        latest = snapshots[-1]
        carried = {a.id: latest.scores.get(a.id, 5.0) for a in active_areas}
        carried[area_id] = valid_score
        wheel_repo.create_snapshot(
            conn,
            recorded_date=today_str,
            month_index=curr_month_idx,
            kind=kind,
            scores=carried,
            max_possible_score=round(len(active_areas) * 10.0, 2),
            reflection_note="",
        )

    settings_repo.update_profile(conn, last_active_date=today_str)
    return get_wheel_overview(conn, today=ref_today)


def set_quarter_spotlights(
    conn: sqlite3.Connection,
    *,
    area_ids: list[str],
    quarter_label: str | None = None,
    today: date | None = None,
) -> list[str]:
    """Set the quarter's Spotlight Areas (enforcing the 2-3 area focus guardrail).

    Behavioral Basis (RESEARCH.md §2):
    Dalton & Spiller (2012, JCR) showed that simultaneously formulating concrete
    plans for too many goals lowers commitment by making cumulative burden salient.
    Capping Spotlights at ``MAX_SPOTLIGHT_AREAS`` (3) keeps daily action manageable.
    """
    deduped = list(dict.fromkeys(area_ids))
    if len(deduped) > MAX_SPOTLIGHT_AREAS:
        raise ValueError(
            f"You can spotlight at most {MAX_SPOTLIGHT_AREAS} areas per quarter "
            "(Dalton & Spiller, 2012: focusing on 2-3 areas prevents commitment collapse)."
        )
    active_ids = {a.id for a in areas_repo.list_life_areas(conn)}
    unknown = [aid for aid in deduped if aid not in active_ids]
    if unknown:
        raise ValueError(f"Unknown life area(s): {', '.join(unknown)}")

    profile = settings_repo.get_profile(conn)
    ref_today = today or local_today(profile.timezone)
    q_label = quarter_label or quarter_label_for(ref_today)
    return wheel_repo.set_spotlights(conn, q_label, deduped)
