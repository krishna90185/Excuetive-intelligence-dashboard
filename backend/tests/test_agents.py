import pytest
from sqlalchemy import func, select

from app.agents import orchestrator
from app.agents.tools import build_server, call_tools
from app.db.models.governance import AgentRun, Finding, Recommendation
from app.services.llm import NullLLM


@pytest.fixture
def ran(seeded):
    orchestrator.run_all(seeded, NullLLM())
    return seeded


def findings(db, agent):
    return db.scalars(select(Finding).join(AgentRun).where(AgentRun.agent == agent)).all()


def recommendations(db, category):
    return db.scalars(select(Recommendation).where(
        Recommendation.category == category, Recommendation.status == "pending")).all()


def test_all_six_agents_succeed_and_leave_evidence(ran):
    runs = ran.scalars(select(AgentRun)).all()
    assert {r.agent for r in runs if r.status == "succeeded"} == set(orchestrator.AGENTS)
    for agent in orchestrator.AGENTS:
        assert findings(ran, agent), agent
    for row in ran.scalars(select(Recommendation).where(Recommendation.status == "pending")):
        assert row.payload["evidence"] and row.payload["assumptions"], row.title


def test_sales_finds_the_south_drop_and_east_stalls(ran):
    titles = " | ".join(f.title for f in findings(ran, "sales"))
    assert "South India" in titles and "East Sales" in titles
    assert recommendations(ran, "sales_review")


def test_workforce_proposes_hiring_for_the_west_team(ran):
    hiring = recommendations(ran, "hiring")
    assert any("West Sales" in r.title for r in hiring)
    assert hiring[0].payload["monthly_cost"] > 0


def test_finance_flags_events(ran):
    assert any("events" in f.title for f in findings(ran, "finance"))


def test_publicity_proposes_funding_within_the_budget_room(ran):
    for row in recommendations(ran, "publicity_funding"):
        assert 0 < row.payload["monthly_cost"] <= row.payload["budget_room"]
    assert any("South" in f.title for f in findings(ran, "publicity"))


def test_finance_challenges_costed_proposals(ran):
    costed = [r for r in ran.scalars(select(Recommendation))
              if r.category in ("hiring", "marketing_budget", "publicity_funding")
              and r.payload.get("monthly_cost")]
    assert costed and all("affordable" in r.payload["finance_challenge"] for r in costed)


def test_running_again_does_not_duplicate_proposals(ran):
    before = ran.scalar(select(func.count(Recommendation.id)))
    orchestrator.run_all(ran, NullLLM())
    assert ran.scalar(select(func.count(Recommendation.id))) == before


def test_one_failing_agent_is_recorded_and_others_continue(seeded, monkeypatch):
    def boom(data):
        raise RuntimeError("broken on purpose")

    monkeypatch.setitem(orchestrator.ANALYSES, "finance", boom)
    orchestrator.run_all(seeded, NullLLM())
    status = dict(seeded.execute(select(AgentRun.agent, AgentRun.status)).all())
    assert status["finance"] == "failed" and status["marketing"] == "succeeded"
    error = seeded.scalar(select(AgentRun.error).where(AgentRun.agent == "finance"))
    assert "broken on purpose" in error


def test_tools_refuse_areas_the_caller_lacks(seeded):
    server = build_server(seeded, {"sales"})
    with pytest.raises(PermissionError):
        call_tools(server, {"finance": ("finance_overview", {})})
