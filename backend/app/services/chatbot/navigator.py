"""LangGraph: understand → check access → gather facts → compose."""

import json
import re
from datetime import date, timedelta
from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.finance import Company
from app.db.models.governance import Recommendation
from app.db.models.org import User
from app.db.models.sales import Region
from app.security.deps import department_scope
from app.security.permissions import areas, may_view
from app.services import (
    documents,
    finance,
    marketing,
    metrics,
    publicity,
    reports,
    sales,
    workforce,
)
from app.services.chatbot.intent import REGION_CODES, Intent, parse
from app.services.llm import grounded
from app.services.metrics import Period

VIEW_AREA = {
    "/": "overview", "/sales": "sales", "/workforce": "workforce", "/finance": "finance",
    "/marketing": "marketing", "/regions": "marketing", "/publicity": "publicity",
    "/simulator": "marketing_spend", "/agents": "agents", "/audit": "audit",
    "/recommendations": "overview", "/reports": "overview",
}
REGION_VIEWS = {"/sales", "/marketing", "/regions"}  # screens that can filter by region
EXPLAIN = {
    "/": "The overview shows headline figures with their change, monthly revenue and spend, "
         "alerts and proposals waiting for a decision.",
    "/sales": "The funnel chart counts leads created in the period and how far they have got: "
              "contacted, qualified, won. The tables break this down by team.",
    "/workforce": "The chart compares open tasks per person across teams; attendance and on-time "
                  "completion are beside it.",
    "/finance": "The charts show spend by category and net cash flow; the dashed line is an "
                "estimate.",
    "/marketing": "The charts show revenue and share of spend by channel, credited to the "
                  "campaign recorded on each lead.",
    "/regions": "Each circle is a market; its area shows attributed revenue.",
    "/publicity": "The chart compares brand reach with its target in each market.",
}
NAMES = {"/": "overview", "/regions": "regional map", "/simulator": "what-if simulator"}


class State(TypedDict, total=False):
    message: str
    context: dict
    intent: Intent
    facts: list[str]
    evidence: list[dict]
    refused: bool
    download: dict | None
    used_llm: bool
    answer: str


def _ask_model(llm, message: str, today: date) -> dict:
    """The model may only choose from fixed values; anything else is ignored."""
    reply = llm.generate(
        "Classify this dashboard command. Reply with JSON only: {\"view\": one of "
        f"{list(VIEW_AREA)} or null, \"region\": one of "
        "[\"NORTH\",\"SOUTH\",\"EAST\",\"WEST\",\"AE\",\"SG\",\"GB\"] or null}.\n"
        f"Command: {message!r}")
    if not reply:
        return {}
    try:
        data = json.loads(re.search(r"\{.*\}", reply, re.S).group(0))
    except (AttributeError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def _gather(db: Session, user: User, intent: Intent, today: date) -> tuple[list, list]:
    allowed = areas(user)
    scope = department_scope(user)
    period = Period(intent.start or today.replace(day=1), intent.end or today)
    region = db.scalars(select(Region).where(Region.code == intent.region)).first() \
        if intent.region else None
    region_id = region.id if region else None
    where = f" in {region.name}" if region else ""
    when = f"{period.start:%d %b %Y} to {period.end:%d %b %Y}"
    company = db.scalars(select(Company)).one()
    if period.end < company.opening_date or period.start > company.as_of_date:
        return [f"There is no data for {when}. Records run from "
                f"{company.opening_date:%b %Y} to {company.as_of_date:%d %b %Y}."], []
    period = Period(max(period.start, company.opening_date), min(period.end, company.as_of_date))
    facts, proof = [], []
    if region and intent.view not in REGION_VIEWS:
        facts.append(f"{NAMES.get(intent.view, intent.view.strip('/')).capitalize()} figures are "
                     "not split by region.")
        region, region_id, where = None, None, ""

    def cite(source: str, ids: list[int]) -> None:
        proof.append({"source": source, "record_count": len(ids), "record_ids": ids[:20]})

    view = intent.view
    if view == "/sales":
        rate = metrics.conversion_rate(db, period, region_id)
        revenue = metrics.revenue(db, period, region_id)
        cite("leads", rate.evidence[0].record_ids)
        cite("deals", revenue.evidence[0].record_ids)
        shown = "not available (no leads closed)" if rate.value is None else f"{rate.value}%"
        facts.append(f"Sales{where}, {when}: conversion rate {shown}, "
                     f"revenue INR {revenue.value:,.0f}.")
        if intent.question == "why":
            earlier = Period(period.start - timedelta(days=182),
                             period.start - timedelta(days=1))
            before = {r["code"]: r for r in sales.conversion_by_region(db, earlier)}
            drops = []
            for r in sales.conversion_by_region(db, period):
                usual = before.get(r["code"], {}).get("conversion_rate")
                if usual and r["conversion_rate"] is not None and r["closed"] >= 20:
                    drops.append((float(usual - r["conversion_rate"]), r, usual))
            drops.sort(key=lambda d: -d[0])
            if drops and drops[0][0] > 0:
                _, r, usual = drops[0]
                facts.append(f"The largest fall was in {r['name']}: {r['conversion_rate']}% "
                             f"against {usual}% over the six months before.")
            else:
                facts.append("No region closed below its earlier rate.")
            reasons = sales.loss_reasons(db, period, region_id)[:3]
            if reasons:
                facts.append("Most recorded loss reasons: " + ", ".join(
                    f"{x['reason'].replace('_', ' ')} ({x['count']})" for x in reasons) + ".")
            facts.append("The records show what changed, not the underlying cause.")
        if intent.question == "stalled":
            if "sales_people" not in allowed:
                raise PermissionError
            rows = sales.stalled(db, today, region_id)
            teams: dict[str, int] = {}
            for row in rows:
                teams[row["team"]] = teams.get(row["team"], 0) + 1
            ranked_teams = sorted(teams.items(), key=lambda t: -t[1])
            by_team = ", ".join(f"{team} {count}" for team, count in ranked_teams)
            facts.append(f"{len(rows)} leads{where} have had no follow-up for 14 days. {by_team}")
            cite("leads", [r["lead_id"] for r in rows])
    elif view == "/finance":
        cash = metrics.cash_position(db, period.end)
        spend = metrics.total_spend(db, period)
        cite("expenses", spend.evidence[0].record_ids)
        facts.append(f"Finance, {when}: spend INR {spend.value:,.0f}; cash position "
                     f"INR {cash.value:,.0f} on {period.end:%d %b %Y}.")
        for flag in finance.unusual_spending(db, period):
            facts.append(flag["explanation"] + f" ({flag['month']:%B %Y}).")
            cite("expenses", flag["record_ids"])
    elif view == "/workforce":
        rows = workforce.employees(db, period, scope)
        groups = sorted(workforce.groups(rows), key=lambda g: -(g["workload_ratio"] or 0))
        facts.append(f"Workforce, {when}: {len(rows)} people. Heaviest load: {groups[0]['name']} "
                     f"with {groups[0]['open_tasks_per_person']} open tasks per person.")
        cite("employees", [r["employee_id"] for r in rows])
    elif view in ("/marketing", "/regions", "/simulator"):
        rows = marketing.campaigns(db, period)
        if region:
            rows = [r for r in rows if r["region"] == region.code]
        best = marketing.rollup(rows, "channel", "channel_name")
        if not best:
            facts.append(f"There is no data on campaigns{where} for {when}.")
        else:
            facts.append(f"Campaigns{where}, {when}: {best[0]['channel_name']} brought the most "
                         f"revenue, INR {best[0]['revenue']:,.0f}.")
            ranked = [r for r in best if r["roi"] is not None]
            if ranked and "marketing_spend" in allowed:
                top = max(ranked, key=lambda r: r["roi"])
                facts.append(f"Best return on spend: {top['channel_name']} ({top['roi']:+.2f}).")
            cite("campaigns", [r["campaign_id"] for r in rows])
    elif view == "/publicity":
        rows = publicity.reach_by_region(db, today)
        short = [r for r in rows if r["gap"] > 0 and (not region or r["region"] == region.code)]
        facts.append("Below reach target: " + (", ".join(
            f"{r['region_name']} by {r['gap']:,}" for r in short) or "none") + ".")
        cite("brand_reach", [i for r in short for i in r["record_ids"]])
    elif view == "/recommendations":
        rows = [r for r in db.scalars(select(Recommendation).where(
            Recommendation.status == "pending"))
            if may_view(user, r.category, r.payload.get("department_id"))]
        facts.append(f"{len(rows)} recommendations are waiting for a decision.")
        cite("recommendations", [r.id for r in rows])
    elif view == "/" and scope is not None:
        rows = workforce.employees(db, period, scope)
        facts.append(f"Overview, {when}: {len(rows)} people in your department.")
        cite("employees", [r["employee_id"] for r in rows])
    elif view == "/":
        conversion = metrics.conversion_rate(db, period, region_id)
        facts.append(f"Overview{where}, {when}: conversion rate "
                     f"{conversion.value if conversion.value is not None else 'not available'}%, "
                     f"{metrics.calls_made(db, period, region_id=region_id).value:,} calls.")
        cite("leads", conversion.evidence[0].record_ids)
    else:
        facts.append(f"Opening {NAMES.get(view, view.strip('/'))}.")
    return facts, proof


def _offer_report(user: User, message: str) -> State:
    text = message.lower()
    kind = next((k for k in reports.KINDS if k.rstrip("s") in text), None)
    if kind is None:
        return {"facts": ["Choose a report on this screen."], "evidence": []}
    if reports.KINDS[kind] not in areas(user):
        return {"refused": True, "facts": [], "evidence": []}
    file_format = "csv" if "csv" in text else "pdf"
    return {"facts": [f"Your {kind} report ({file_format.upper()}) is ready to download."],
            "evidence": [], "download": {"kind": kind, "format": file_format}}


def answer(db: Session, user: User, llm, message: str, context: dict) -> dict:
    today = db.scalars(select(Company.as_of_date)).one()

    def understand(state: State) -> State:
        intent = parse(message, today, context)
        used = False
        if llm.available and intent.view is None and intent.question != "policy":
            guess = _ask_model(llm, message, today)
            if guess.get("view") in VIEW_AREA:
                intent.view, used = guess["view"], True
                if guess.get("region") in REGION_CODES:
                    intent.region = intent.region or guess["region"]
        # the overview has no region filter, so a regional question goes to a screen that has one
        if intent.view == "/" and intent.region:
            for view in ("/regions", "/sales"):
                if VIEW_AREA[view] in areas(user):
                    intent.view = view
                    break
        return {"intent": intent, "used_llm": used}

    def check(state: State) -> State:
        view = state["intent"].view
        return {"refused": view is not None and VIEW_AREA[view] not in areas(user)}

    def gather(state: State) -> State:
        intent = state["intent"]
        if state["refused"]:
            return {"facts": [], "evidence": []}
        if intent.question == "policy":
            found = documents.search(db, message, "policy", limit=1)
            if found:
                return {"facts": [f"{found[0].title}: {found[0].body}"],
                        "evidence": [{"source": "documents", "record_count": 1,
                                      "record_ids": [found[0].id]}]}
        if intent.view is None:
            return {"facts": ["I could not tell which view you mean. Try “sales”, “finance”, "
                              "“marketing” or “why did conversions fall last month?”."],
                    "evidence": []}
        if intent.view == "/reports":
            return _offer_report(user, message)
        try:
            facts, proof = _gather(db, user, intent, today)
        except PermissionError:
            return {"refused": True, "facts": [], "evidence": []}
        if intent.question == "explain" and intent.view in EXPLAIN:
            facts = [EXPLAIN[intent.view], *facts]
        return {"facts": facts, "evidence": proof}

    def compose(state: State) -> State:
        if state["refused"]:
            return {"answer": "Your role does not have access to that."}
        text = " ".join(state["facts"])
        if llm.available and state["evidence"]:
            rephrased = llm.generate(
                "Answer the question in at most four sentences using ONLY these facts. Do not add "
                f"numbers or causes.\nQuestion: {message!r}\nFacts: {text}")
            if rephrased and grounded(rephrased, f"{text} {message}"):
                return {"answer": rephrased, "used_llm": True}
        return {"answer": text}

    graph = StateGraph(State)
    previous = START
    for name, node in (("understand", understand), ("check", check), ("gather", gather),
                       ("compose", compose)):
        graph.add_node(name, node)
        graph.add_edge(previous, name)
        previous = name
    graph.add_edge(previous, END)
    final: dict[str, Any] = graph.compile().invoke({})

    intent = final["intent"]
    filters = {}
    if intent.region and intent.view in REGION_VIEWS:
        filters["region"] = intent.region
    if intent.start:
        filters.update({"from": intent.start.isoformat(), "to": intent.end.isoformat()})
    return {"view": None if final["refused"] else intent.view, "filters": filters,
            "answer": final["answer"], "facts": final.get("facts", []),
            "evidence": final.get("evidence", []), "used_llm": final["used_llm"],
            "download": final.get("download")}
