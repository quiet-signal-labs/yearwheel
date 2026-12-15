"""Repository for coach conversation messages and structured approval proposals."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass

from yearwheel.config import utc_now_iso


@dataclass(frozen=True)
class CoachMessageRecord:
    id: int
    channel: str
    thread_kind: str
    role: str
    content: str
    provider_used: str | None
    model_used: str | None
    duration_ms: int | None
    created_at: str


@dataclass(frozen=True)
class CoachProposalRecord:
    id: int
    kind: str
    summary: str
    payload: dict[str, object]
    status: str
    created_at: str
    resolved_at: str | None


def list_messages(
    conn: sqlite3.Connection,
    *,
    thread_kind: str | None = None,
    limit: int = 50,
) -> list[CoachMessageRecord]:
    if thread_kind:
        rows = conn.execute(
            """
            SELECT * FROM coach_messages
            WHERE thread_kind = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (thread_kind, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            """
            SELECT * FROM coach_messages
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [
        CoachMessageRecord(
            id=int(r["id"]),
            channel=str(r["channel"]),
            thread_kind=str(r["thread_kind"]),
            role=str(r["role"]),
            content=str(r["content"]),
            provider_used=str(r["provider_used"]) if r["provider_used"] else None,
            model_used=str(r["model_used"]) if r["model_used"] else None,
            duration_ms=int(r["duration_ms"]) if r["duration_ms"] is not None else None,
            created_at=str(r["created_at"]),
        )
        for r in reversed(rows)
    ]


def add_message(
    conn: sqlite3.Connection,
    *,
    channel: str,
    thread_kind: str,
    role: str,
    content: str,
    provider_used: str | None = None,
    model_used: str | None = None,
    duration_ms: int | None = None,
) -> CoachMessageRecord:
    now = utc_now_iso()
    cursor = conn.execute(
        """
        INSERT INTO coach_messages
            (channel, thread_kind, role, content, provider_used, model_used, duration_ms, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (channel, thread_kind, role, content.strip(), provider_used, model_used, duration_ms, now),
    )
    mid = int(cursor.lastrowid or 0)
    return CoachMessageRecord(
        id=mid,
        channel=channel,
        thread_kind=thread_kind,
        role=role,
        content=content.strip(),
        provider_used=provider_used,
        model_used=model_used,
        duration_ms=duration_ms,
        created_at=now,
    )


def _row_to_proposal(r: sqlite3.Row) -> CoachProposalRecord:
    try:
        parsed = json.loads(str(r["payload_json"]))
        payload: dict[str, object] = parsed if isinstance(parsed, dict) else {}
    except ValueError:
        payload = {}
    return CoachProposalRecord(
        id=int(r["id"]),
        kind=str(r["kind"]),
        summary=str(r["summary"]),
        payload=payload,
        status=str(r["status"]),
        created_at=str(r["created_at"]),
        resolved_at=str(r["resolved_at"]) if r["resolved_at"] else None,
    )


def list_proposals(
    conn: sqlite3.Connection, *, status: str | None = None, limit: int = 20
) -> list[CoachProposalRecord]:
    if status:
        rows = conn.execute(
            "SELECT * FROM coach_proposals WHERE status = ? ORDER BY id DESC LIMIT ?",
            (status, limit),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT * FROM coach_proposals ORDER BY id DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [_row_to_proposal(r) for r in rows]


def get_proposal(conn: sqlite3.Connection, proposal_id: int) -> CoachProposalRecord | None:
    row = conn.execute("SELECT * FROM coach_proposals WHERE id = ?", (proposal_id,)).fetchone()
    return _row_to_proposal(row) if row else None


def create_proposal(
    conn: sqlite3.Connection,
    *,
    kind: str,
    summary: str,
    payload: dict[str, object],
) -> CoachProposalRecord:
    now = utc_now_iso()
    cursor = conn.execute(
        """
        INSERT INTO coach_proposals (kind, summary, payload_json, status, created_at)
        VALUES (?, ?, ?, 'pending', ?)
        """,
        (kind, summary.strip(), json.dumps(payload), now),
    )
    pid = int(cursor.lastrowid or 0)
    return CoachProposalRecord(
        id=pid,
        kind=kind,
        summary=summary.strip(),
        payload=payload,
        status="pending",
        created_at=now,
        resolved_at=None,
    )


def resolve_proposal(
    conn: sqlite3.Connection, proposal_id: int, status: str
) -> CoachProposalRecord | None:
    now = utc_now_iso()
    conn.execute(
        "UPDATE coach_proposals SET status = ?, resolved_at = ? WHERE id = ?",
        (status, now, proposal_id),
    )
    return get_proposal(conn, proposal_id)
