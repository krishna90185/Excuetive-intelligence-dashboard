"""Read-only MCP tools. Agents and the chatbot get data only through these."""

import asyncio
import json

from mcp.client.client import Client
from mcp.server.mcpserver import MCPServer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.common import as_of, plain
from app.db.models.org import Department
from app.services import documents, finance, marketing, publicity, sales, workforce
from app.services.metrics import Period, conversion_rate, revenue
from app.services.periods import add_months, month_end

TOOL_AREAS = {
    "sales_overview": "sales_people",
    "workforce_overview": "workforce",
    "finance_overview": "finance",
    "marketing_overview": "marketing_spend",
    "publicity_overview": "publicity",
}


def _windows(db: Session) -> tuple:
    """Today, the last complete month, the six before it, and the last three complete months."""
    today = as_of(db)
    last = add_months(today, -1)
    month = Period(last, month_end(last))
    history = Period(add_months(last, -6), month_end(add_months(last, -1)))
    quarter = Period(add_months(last, -2), month.end)
    half = Period(add_months(last, -5), month.end)
    return today, month, history, quarter, half


def build_server(db: Session, allowed: set[str]) -> MCPServer:
    server = MCPServer("executive-dashboard")

    @server.tool()
    async def sales_overview() -> dict:
        """Funnel, teams, regional conversion, stalled leads and sales people."""
        today, month, history, quarter, _ = _windows(db)
        regions = sales.conversion_by_region(db, month)
        return plain({
            "closed_lead_ids": {r["code"]: conversion_rate(db, month, r["region_id"])
                                .evidence[0].record_ids for r in regions},
            "month": month.start, "funnel": sales.funnel(db, month),
            "teams": sales.teams(db, month),
            "regions": regions,
            "regions_before": sales.conversion_by_region(db, history),
            "loss_reasons": sales.loss_reasons(db, month),
            "stalled": sales.stalled(db, today),
            "people": sales.employees(db, quarter),
            "sales_department_id": db.scalar(
                select(Department.id).where(Department.code == "SALES")),
        })

    @server.tool()
    async def workforce_overview() -> dict:
        """Attendance, task and workload figures by employee and team."""
        today, month, _, _, _ = _windows(db)
        rows = workforce.employees(db, month)
        groups = workforce.groups(rows)
        for group in groups:
            group["average_monthly_cost"] = workforce.average_monthly_cost(
                db, group["department_id"], today)
        return plain({"month": month.start, "employees": rows, "groups": groups})

    @server.tool()
    async def finance_overview() -> dict:
        """Cash, budget variance and unusual spending."""
        today, month, _, _, _ = _windows(db)
        return plain({
            "month": month.start, "as_of": today,
            "cash": finance.affordability(db, 0, today),
            "variance": finance.budget_variance(db, month),
            "unusual": finance.unusual_spending(db, month),
            "expenses": finance.expense_by_category(db, month),
        })

    @server.tool()
    async def affordability(monthly_amount: float) -> dict:
        """Whether a new monthly commitment can be met."""
        return finance.affordability(db, monthly_amount, as_of(db))

    TOOL_AREAS.setdefault("affordability", "finance")

    @server.tool()
    async def marketing_overview() -> dict:
        """Campaign results by channel and region over the last six complete months."""
        _, _, _, _, half = _windows(db)
        rows = marketing.campaigns(db, half)
        notes = {}
        for region in marketing.regions(db, half):
            found = documents.search(db, "customer channels that convert", "market_research",
                                     region["region_id"], 1)
            if found:
                notes[region["region"]] = {"id": found[0].id, "title": found[0].title}
        return plain({
            "research_notes": notes,
            "from": half.start, "to": half.end,
            "channels": marketing.rollup(rows, "channel", "channel_name"),
            "regions": marketing.regions(db, half),
            "campaign_ids": [r["campaign_id"] for r in rows],
            "unattributed": marketing.unattributed(db, half),
            "revenue": revenue(db, half).value,
        })

    @server.tool()
    async def publicity_overview() -> dict:
        """Brand reach, budget room and cost per person reached."""
        today = as_of(db)
        return plain({
            "as_of": today, "reach": publicity.reach_by_region(db, today),
            "budget": publicity.budget_room(db, today),
            "cost_per_reach": publicity.cost_per_reach(db, today),
        })

    server.allowed_areas = set(allowed)
    return server


def call_tools(server: MCPServer, calls: dict[str, tuple[str, dict]]) -> dict:
    """Run several tools in one MCP session: {key: (tool name, arguments)} -> {key: result}."""
    for name, _ in calls.values():
        if TOOL_AREAS[name] not in server.allowed_areas:
            raise PermissionError(f"Not allowed to use {name}")

    async def run() -> dict:
        results = {}
        async with Client(server) as client:
            for key, (name, arguments) in calls.items():
                response = await client.call_tool(name, arguments)
                text = response.content[0].text
                if response.is_error:
                    raise RuntimeError(f"{name} failed: {text}")
                results[key] = json.loads(text)
        return results

    return asyncio.run(run())
