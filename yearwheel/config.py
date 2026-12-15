"""Application configuration, default Wheel of Life areas, and timezone utilities."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 7420

# Behavioral Basis (RESEARCH.md §2):
# All 11 areas are measured monthly so no life domain silently decays, while users
# designate 2-3 Quarterly Spotlight Areas to prevent multi-goal commitment collapse
# (Dalton & Spiller, 2012, Journal of Consumer Research).
MAX_SPOTLIGHT_AREAS = 3

# Behavioral Basis (RESEARCH.md §3):
# Emergency Reserves ("slack with a cost") increase goal-adherence days by ~40%
# (Sharif & Shu, 2017, JMR) and prevent catastrophic post-break churn
# (Silverman & Barasch, 2023, JCR).
DEFAULT_MONTHLY_GRACE_QUOTA = 2

# Behavioral Basis (RESEARCH.md §5):
# Returning after a 4+ day lapse opens a zero-guilt Fresh Start card instead of a
# wall of overdue tasks (Epstein et al., Lived Informatics; Dai, Milkman & Riis, 2014).
FRESH_START_LAPSE_DAYS = 4


@dataclass(frozen=True)
class DefaultLifeArea:
    id: str
    name: str
    description: str
    sort_order: int


DEFAULT_LIFE_AREAS: tuple[DefaultLifeArea, ...] = (
    DefaultLifeArea(
        "health-fitness",
        "Health & Fitness",
        "Your body, strength, sleep, nutrition, and consistent movement.",
        1,
    ),
    DefaultLifeArea(
        "family-friends",
        "Family & Friends",
        "The depth, warmth, and regularity of your closest relationships.",
        2,
    ),
    DefaultLifeArea(
        "love-romance",
        "Love & Romance",
        "Romantic connection, intimacy, partnership, or intentional dating.",
        3,
    ),
    DefaultLifeArea(
        "fun-recreation",
        "Fun & Recreation",
        "Play, travel, hobbies, and restorative offline time purely for joy.",
        4,
    ),
    DefaultLifeArea(
        "spirituality",
        "Spirituality",
        "Inner grounding, stillness, gratitude, meditation, faith, or quiet reflection.",
        5,
    ),
    DefaultLifeArea(
        "energetics",
        "Energetics",
        "Your daily physical and emotional vibe: how charged, clear-headed, and light you feel.",
        6,
    ),
    DefaultLifeArea(
        "self-worth",
        "Self-Worth",
        "Self-respect, confidence, and keeping the small promises you make to yourself.",
        7,
    ),
    DefaultLifeArea(
        "physical-environment",
        "Physical Environment",
        "Your home, workspace, and surroundings—whether your spaces calm you or drain you.",
        8,
    ),
    DefaultLifeArea(
        "career",
        "Career",
        "Your craft, autonomy, forward momentum, and meaningful professional growth.",
        9,
    ),
    DefaultLifeArea(
        "finance-wealth",
        "Finance & Wealth",
        "Financial peace of mind, debt clarity, runway, and long-term asset building.",
        10,
    ),
    DefaultLifeArea(
        "contribution-purpose",
        "Contribution & Purpose",
        "Teaching, mentoring, creating, and leaving people better off beyond your own goals.",
        11,
    ),
)


def utc_now_iso() -> str:
    """Current UTC timestamp in RFC 3339 format."""
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


def resolve_tz(tz_name: str) -> ZoneInfo:
    """Resolve an IANA timezone name, falling back safely to UTC."""
    try:
        return ZoneInfo(tz_name)
    except (ZoneInfoNotFoundError, KeyError, ValueError):
        return ZoneInfo("UTC")


def local_today(tz_name: str = "UTC") -> date:
    """Return today's local calendar date in the user's IANA timezone."""
    return datetime.now(resolve_tz(tz_name)).date()


def quarter_label_for(d: date) -> str:
    """Format a date into its quarter label, e.g. 'Q2 2027'."""
    q = ((d.month - 1) // 3) + 1
    return f"Q{q} {d.year}"
