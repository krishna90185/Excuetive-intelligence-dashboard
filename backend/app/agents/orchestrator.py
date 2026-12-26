"""LangGraph workflow: five specialists, the finance challenge, then the executive agent."""

import logging
from collections.abc import Callable
from dataclasses import asdict
from datetime import UTC, datetime
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.agents import executive, finance, marketing, publicity, sales, workforce
from app.agents.base import Output
from app.agents.tools import build_server, call_tools
from app.db.models.governance import AgentRun, Finding, Recommendation
from app.security.permissions import ALL_AREAS

log = logging.getLogger(__name__)
SPECIALISTS = ["sales", "workforce", "finance", "marketing", "publicity"]
AGENTS = [*SPECIALISTS, "executive"]
LOCK_SQL = "SELECT pg_try_advisory_lock(727001)"
UNLOCK_SQL = "SELECT pg_advisory_unlock(727001)"


class AlreadyRunning(RuntimeError):
    """Another process (API or scheduled worker) is running the agents."""


ANALYSES: dict[str, Callable] = {
    "sales": sales.analyse, "workforce": workforce.analyse, "finance": finance.analyse,
    "marketing": marketing.analyse, "publicity": publicity.analyse, "executive": executive.analyse,
}


class State(TypedDict):
    findings: list
    proposals: list  # (run id, Proposal)
    failed: list


def _execute(db: Session, agent: str, produce: Callable[[], Output],
             on_event: Callable[[dict], None]) -> tuple[AgentRun, Output | None]:
    run = AgentRun(agent=agent, status="running")
    db.add(run)
    db.commit()
    on_event({"type": "agent", "agent": agent, "status": "running", "run_id": run.id})
    output = None
    try:
        output = produce()
        run.status = "succeeded"
        for finding in output.findings:
            db.add(Finding(run_id=run.id, title=finding.title, payload=asdict(finding)))
    except Exception as error:  # one agent failing must not stop the others
        db.rollback()  # a database error leaves the transaction unusable until rolled back
        run.status = "failed"
        run.error = f"{type(error).__name__}: {error}"[:2000]
    run.finished_at = datetime.now(UTC)
    db.commit()
    on_event({"type": "agent", "agent": agent, "status": run.status, "run_id": run.id})
    return run, output


def _save_proposals(db: Session, proposals: list, failed: list) -> list:
    """Stores the proposals and returns those still open for a decision."""
    existing = {r.payload.get("key"): r for r in db.scalars(select(Recommendation))}
    open_ones, seen = [], set()
    for run_id, p in proposals:
        payload = {
            "key": p.key, "metrics": p.metrics, "evidence": p.evidence,
            "assumptions": p.assumptions, "expected_impact": p.expected_impact,
            "limitations": p.limitations, "department_id": p.department_id,
            "monthly_cost": p.monthly_cost, **p.extra,
        }
        seen.add(p.key)
        row = existing.get(p.key)
        if row and row.status in ("approved", "rejected"):
            continue  # a person has decided; do not ask again
        if not row:
            row = Recommendation(status="pending")
            db.add(row)
            existing[p.key] = row
        row.run_id, row.category, row.title = run_id, p.category, p.title
        row.description, row.priority, row.payload = p.description, p.priority, payload
        row.confidence = p.confidence
        open_ones.append((run_id, p))
    # a pending proposal that its agent no longer makes is out of date
    for row in existing.values():
        if row.status == "pending" and row.run_id and row.payload.get("key") not in seen:
            if db.get(AgentRun, row.run_id).agent not in failed:
                db.delete(row)
    db.commit()
    return open_ones


def run_all(db: Session, llm, on_event: Callable[[dict], None] = lambda event: None) -> None:
    engine = db.get_bind().engine
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as lock:
        if not lock.scalar(text(LOCK_SQL)):
            raise AlreadyRunning("The agents are already running")
        try:
            _run(db, llm, on_event)
        finally:
            lock.execute(text(UNLOCK_SQL))


def _run(db: Session, llm, on_event: Callable[[dict], None]) -> None:
    server = build_server(db, set(ALL_AREAS))

    def specialist(name: str):
        def node(state: State) -> dict:
            def produce() -> Output:
                data = call_tools(server, {"data": (f"{name}_overview", {})})["data"]
                return ANALYSES[name](data)

            run, output = _execute(db, name, produce, on_event)
            if output is None:
                return {"failed": [*state["failed"], name]}
            return {"findings": [*state["findings"], *output.findings],
                    "proposals": [*state["proposals"],
                                  *[(run.id, p) for p in output.proposals]]}
        return node

    def finance_challenge(state: State) -> dict:
        failed = list(state["failed"])
        try:
            for _, proposal in state["proposals"]:
                if proposal.monthly_cost:
                    verdict = call_tools(server, {"v": (
                        "affordability", {"monthly_amount": proposal.monthly_cost})})["v"]
                    proposal.extra["finance_challenge"] = verdict
                    if not verdict["affordable"]:
                        proposal.priority = "low"
        except Exception:  # keep the proposals; the summary says the check is missing
            log.exception("Finance challenge failed")
            db.rollback()
            failed.append("finance challenge")
        return {"proposals": _save_proposals(db, state["proposals"], failed), "failed": failed}

    def summarise(state: State) -> dict:
        _execute(db, "executive", lambda: ANALYSES["executive"]({
            "findings": state["findings"], "proposals": [p for _, p in state["proposals"]],
            "failed": state["failed"], "llm": llm}), on_event)
        return {}

    graph = StateGraph(State)
    steps = [(name, specialist(name)) for name in SPECIALISTS]
    steps += [("finance_challenge", finance_challenge), ("executive", summarise)]
    previous = START
    for name, node in steps:  # one after another: they share a database session
        graph.add_node(name, node)
        graph.add_edge(previous, name)
        previous = name
    graph.add_edge(previous, END)
    graph.compile().invoke({"findings": [], "proposals": [], "failed": []})
