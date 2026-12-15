"""Telegram message formatting and inline keyboard builders."""

from __future__ import annotations

from yearwheel.coach.engine import ExecutedActionSummary
from yearwheel.storage.repositories.coach import CoachProposalRecord


def format_action_footer(executed: ExecutedActionSummary) -> str:
    """Summarize immediately-executed low-stakes daily actions cleanly."""
    parts: list[str] = []
    if executed.completed_tasks:
        parts.append("✓ Checked off: " + ", ".join(executed.completed_tasks))
    if executed.uncompleted_tasks:
        parts.append("↩ Reopened: " + ", ".join(executed.uncompleted_tasks))
    if executed.added_tasks:
        parts.append("+ Added today: " + ", ".join(executed.added_tasks))
    if executed.grace_pass_applied:
        parts.append("🛡 Applied 1 Monthly Grace Pass today")
    if not parts:
        return ""
    return "\n\n" + "\n".join(parts) + "\n(Reply 'undo' if I misread anything.)"


def proposal_keyboard(proposal: CoachProposalRecord) -> dict[str, object]:
    """Build Telegram inline approval buttons for high-stakes structural proposals."""
    return {
        "inline_keyboard": [
            [
                {"text": "✓ Apply to Yearwheel", "callback_data": f"proposal:apply:{proposal.id}"},
                {"text": "✕ Dismiss", "callback_data": f"proposal:dismiss:{proposal.id}"},
            ]
        ]
    }


def evening_checkin_keyboard(grace_remaining: int) -> dict[str, object]:
    """Build autonomy-supportive quick-reply buttons for evening check-ins."""
    row: list[dict[str, str]] = []
    if grace_remaining > 0:
        row.append(
            {
                "text": f"🛡 Use Grace Pass ({grace_remaining} left)",
                "callback_data": "grace:apply",
            }
        )
    if not row:
        return {}
    return {"inline_keyboard": [row]}
