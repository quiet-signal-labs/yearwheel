"""Official Python MCP stdio server (``yearwheel mcp``).

IMPORTANT: stdout is reserved strictly for JSON-RPC MCP frames. Never print() here.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from mcp.server.mcpserver import MCPServer

from yearwheel.home import resolve_home
from yearwheel.mcp.client import CoreClient

INSTRUCTIONS = """\
Yearwheel is the user's local-first 1-Year Life Fulfillment journal and planner.

You can read their Wheel of Life scores, 12-month trajectory, 1-year vision,
quarterly WOOP themes, and today's daily planner; check off or add today's tasks;
and submit draft proposals (monthly Wheel re-scores or WOOP goal updates) that
wait for the user's explicit Apply click in the dashboard.

You cannot read or write secrets, change settings, or delete data. Never ask
for the user's dashboard token or read data/dashboard-token.
"""


def build_mcp_server(
    data_dir: Path | None = None, *, client: CoreClient | None = None
) -> MCPServer:
    """Create the configured Yearwheel MCPServer bound to ``data_dir``."""
    resolved_data = data_dir if data_dir is not None else (resolve_home() / "data")
    core = client if client is not None else CoreClient(resolved_data)

    mcp = MCPServer("yearwheel", instructions=INSTRUCTIONS)

    @mcp.tool()
    async def get_wheel_overview() -> dict[str, object]:
        """Return current 11-area Wheel of Life scores, Month 1 deltas, Spotlights, and Habit -> Wheel insights."""
        return await core.request("GET", "/api/wheel")

    @mcp.tool()
    async def get_trajectory() -> dict[str, object]:
        """Return the 12-month 0-110 fulfillment trajectory series and monthly reflections."""
        data = await core.request("GET", "/api/wheel")
        overview = data.get("overview")
        if isinstance(overview, dict):
            return {
                "challenge_title": overview.get("challenge_title"),
                "total_score": overview.get("total_score"),
                "delta_total": overview.get("delta_total"),
                "max_possible_score": overview.get("max_possible_score"),
                "trajectory": overview.get("trajectory", []),
            }
        return data

    @mcp.tool()
    async def get_vision_and_goals() -> dict[str, object]:
        """Return 1-Year Vision statements per life area and active Quarterly WOOP Themes & milestones."""
        wheel_data = await core.request("GET", "/api/wheel")
        goals_data = await core.request("GET", "/api/goals")
        overview = wheel_data.get("overview")
        areas = overview.get("areas", []) if isinstance(overview, dict) else []
        visions = [
            {"id": a["id"], "name": a["name"], "score": a["current_score"], "vision": a["vision"]}
            for a in areas
            if isinstance(a, dict)
        ]
        return {"visions": visions, "goals": goals_data.get("goals", [])}

    @mcp.tool()
    async def get_today_planner() -> dict[str, object]:
        """Return today's Daily Planner tasks (with IDs), flexible streaks, Grace Passes, and Coming Up items."""
        return await core.request("GET", "/api/planner")

    @mcp.tool()
    async def complete_task(task_id: int, completed: bool = True) -> dict[str, object]:
        """Mark a daily planner task completed (or uncompleted) by its integer task_id."""
        return await core.request(
            "PATCH",
            f"/api/planner/tasks/{task_id}",
            json_body={"completed": completed},
        )

    @mcp.tool()
    async def add_today_task(
        title: str,
        section: Literal["today", "morning", "midday", "evening"] = "today",
        task_date: str | None = None,
        area_id: str | None = None,
    ) -> dict[str, object]:
        """Add a task to today's planner (or a future YYYY-MM-DD date in Coming Up)."""
        body: dict[str, object] = {"title": title, "section": section}
        if task_date:
            body["task_date"] = task_date
        if area_id:
            body["area_id"] = area_id
        return await core.request("POST", "/api/planner/tasks", json_body=body)

    @mcp.tool()
    async def propose_wheel_checkin(
        scores: dict[str, float],
        reflection_note: str = "",
        is_official_monthly: bool = True,
    ) -> dict[str, object]:
        """Submit a draft Wheel of Life score update proposal for the user to approve in the Dashboard."""
        return await core.request(
            "POST",
            "/api/coach/proposals",
            json_body={
                "kind": "score_update",
                "summary": f"Wheel check-in ({len(scores)} areas updated)",
                "payload": {
                    "scores": scores,
                    "reflection_note": reflection_note,
                    "is_official_monthly": is_official_monthly,
                },
            },
        )

    @mcp.tool()
    async def propose_goal_or_vision(
        title: str,
        obstacle: str = "",
        if_then_plan: str = "",
        area_ids: list[str] | None = None,
        milestones: list[str] | None = None,
    ) -> dict[str, object]:
        """Submit a draft Quarterly WOOP Theme proposal for the user to approve in the Dashboard."""
        return await core.request(
            "POST",
            "/api/coach/proposals",
            json_body={
                "kind": "goal_update",
                "summary": f"Add Quarterly WOOP Theme: {title}",
                "payload": {
                    "title": title,
                    "obstacle": obstacle,
                    "if_then_plan": if_then_plan,
                    "area_ids": area_ids or [],
                    "milestones": milestones or [],
                },
            },
        )

    return mcp


def run_stdio_server(data_dir: Path | None = None) -> None:
    """Start the Yearwheel MCP server on stdio."""
    server = build_mcp_server(data_dir=data_dir)
    server.run(transport="stdio")
