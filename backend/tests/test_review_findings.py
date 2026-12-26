"""One test per finding of the final code review."""

from datetime import date, datetime

import pytest
from sqlalchemy import select, text

from app.agents import orchestrator
from app.db.models.governance import AgentRun, Decision, Finding, Recommendation
from app.db.models.org import Department, User
from app.services import events, finance
from app.services.llm import NullLLM, get_llm
from app.services.metrics import Period


def get(client, auth, path, role="md"):
    return client.get(f"/api/v1{path}", headers=auth(role))


def chat(client, auth, message, role="md", context=None):
    client.app.dependency_overrides[get_llm] = lambda: NullLLM()
    return client.post("/api/v1/chat", json={"message": message, "context": context or {}},
                       headers=auth(role))


def run(seeded):
    orchestrator.run_all(seeded, NullLLM())


def recommendations(seeded, *where):
    return seeded.scalars(select(Recommendation).where(*where)).all()


# C1
def test_live_updates_free_their_listener_and_hold_no_session(client):
    from app.api.v1.agents import socket_allowed
    from app.db.session import get_session

    client.app.dependency_overrides[socket_allowed] = lambda: lambda token: True
    client.app.dependency_overrides[get_session] = lambda: pytest.fail("held a session")
    before = len(events._listeners)
    for _ in range(20):
        with client.websocket_connect("/api/v1/ws") as socket:
            socket.send_text("token")
            assert socket.receive_json() == {"type": "ready"}
    assert len(events._listeners) == before


# C2
def test_company_cash_is_only_shown_to_finance_readers(client, auth, seeded):
    run(seeded)
    for role in ("hr_manager", "marketing_manager"):
        body = get(client, auth, "/recommendations", role)
        assert "finance_challenge" in body.text and "affordable" in body.text
        assert "cash" not in {k for r in body.json()["items"]
                              for k in (r["finance_challenge"] or {})}
    md = get(client, auth, "/recommendations").json()["items"]
    assert any("cash" in (r["finance_challenge"] or {}) for r in md)


# I1
def test_department_manager_sees_only_their_department(client, auth, seeded):
    body = get(client, auth, "/overview", "department_manager").json()
    assert [d["department"] for d in body["departments"]] == ["Publicity and Funding"]
    assert set(body["kpis"]) == {"active_employees"}
    assert body["kpis"]["active_employees"]["value"] == body["departments"][0]["headcount"]
    assert not any("West Sales" in a["title"] for a in body["alerts"])
    answer = chat(client, auth, "overview", "department_manager").json()["answer"]
    assert "calls" not in answer and "conversion" not in answer
    report = get(client, auth, "/reports/overview", "department_manager").text
    assert "Calls made" not in report and "Conversion" not in report


# I2
def test_department_manager_without_a_department_is_refused(client, auth, seeded):
    user = seeded.scalars(select(User).where(User.role == "department_manager")).one()
    user.department_id = None
    seeded.commit()
    for path in ("/workforce/employees", "/workforce/summary", "/overview", "/reports/workforce"):
        assert get(client, auth, path, "department_manager").status_code == 403, path


# I3
def test_sales_manager_reads_training_only_for_sales(seeded):
    from app.security.permissions import may_view

    user = seeded.scalars(select(User).where(User.role == "sales_manager")).one()
    other = seeded.scalar(select(Department.id).where(Department.code == "HR"))
    assert may_view(user, "training", user.department_id)
    assert not may_view(user, "training", other)


# I4
def test_no_unusual_spending_without_six_months_of_history(seeded):
    assert finance.unusual_spending(seeded, Period(date(2025, 1, 1), date(2025, 6, 30))) == []


# I5
def test_seeded_outcomes_use_three_real_months(data):
    from app.db.seed.history import with_history

    north = with_history(data)["recommendations"][0]["payload"]["outcome"]
    region = next(r["id"] for r in data["regions"] if r["code"] == "NORTH")
    channel = next(c["id"] for c in data["channels"] if c["code"] == "search")
    ids = {c["id"] for c in data["campaigns"]
           if c["region_id"] == region and c["channel_id"] == channel}
    months = {(2025, 12), (2026, 1), (2026, 2)}
    assert north["baseline"] == sum(
        1 for x in data["leads"] if x["campaign_id"] in ids
        and (x["created_on"].year, x["created_on"].month) in months)


# I6
def test_no_comparison_with_periods_before_the_records_start(client, auth):
    body = get(client, auth, "/overview?from=2025-07-01&to=2026-12-26").json()
    assert body["comparison_period"] is None
    assert all(k["change_percent"] is None for k in body["kpis"].values())


# I7
def test_sales_drill_down_respects_the_region(client, auth):
    summary = get(client, auth, "/sales/summary?region=AE").json()
    for team in summary["teams"]:
        people = get(client, auth, f"/sales/teams/{team['team_id']}/employees?region=AE").json()
        assert sum(p["calls"] for p in people["items"]) == team["calls"]
        one = people["items"][0]
        detail = get(client, auth, f"/sales/employees/{one['employee_id']}?region=AE").json()
        assert detail["employee"]["calls"] == one["calls"]


# I8
def test_chat_counts_only_the_regions_calls(client, auth):
    whole = chat(client, auth, "overview").json()["answer"]
    south = chat(client, auth, "overview for south").json()
    company_calls = whole.split("%, ")[1]
    assert company_calls not in south["answer"]
    assert south["view"] == "/regions" and south["filters"]["region"] == "SOUTH"


# I9
def test_region_filter_is_applied_or_said_not_to_be(client, auth):
    body = get(client, auth, "/marketing/summary?region=SOUTH").json()
    assert {c["region"] for c in body["campaigns"]} == {"SOUTH"}
    reply = chat(client, auth, "show south finance").json()
    assert "region" not in reply["filters"] and "not split by region" in reply["answer"]


# I10
@pytest.mark.parametrize("query", [
    "from=2024-06-01&to=2024-06-30", "from=0202-03-01", "to=9999-12-31", "to=0001-01-01",
    "from=1990-01-01"])
def test_dates_outside_the_records_never_crash(client, auth, query):
    for path in ("/overview", "/finance/summary", "/sales/summary", "/marketing/summary",
                 "/marketing/regions/SOUTH", "/reports/finance"):
        assert get(client, auth, f"{path}?{query}").status_code in (200, 422), path


# I11
@pytest.mark.parametrize("context", [
    {"view": "/login"}, {"view": ["a"]}, {"filters": ["a"]}, {"filters": {"region": {"a": 1}}},
    {"filters": {"from": 1, "to": 2}}, {"filters": {"region": "XX"}},
    {"filters": {"from": "0001-01-01", "to": "0001-01-02"}}])
def test_malformed_chat_context_is_rejected_or_ignored(client, auth, context):
    for message in ("why", "overview"):
        response = chat(client, auth, message, context=context)
        assert response.status_code in (200, 422)
        assert "XX" not in response.text or response.status_code == 422


# I12
def test_a_database_error_in_one_agent_does_not_stop_the_run(seeded, monkeypatch):
    from app.services import workforce

    monkeypatch.setattr(workforce, "employees",
                        lambda db, *a, **k: db.execute(text("SELECT * FROM missing_table")))
    run(seeded)
    states = {r.agent: r.status for r in seeded.scalars(select(AgentRun).order_by(AgentRun.id))}
    assert states["workforce"] == "failed"
    assert states["sales"] == states["executive"] == "succeeded"
    assert "running" not in states.values()


def test_a_failed_finance_challenge_keeps_the_proposals(seeded, monkeypatch):
    real = finance.affordability

    def broken(db, amount, as_of):
        if amount:
            db.execute(text("SELECT * FROM missing_table"))
        return real(db, amount, as_of)

    monkeypatch.setattr(finance, "affordability", broken)
    run(seeded)
    assert recommendations(seeded, Recommendation.category == "sales_review")


# I13
def test_only_one_run_at_a_time(seeded, seeded_engine):
    with seeded_engine.connect() as other:
        other.execute(text(orchestrator.LOCK_SQL))
        with pytest.raises(orchestrator.AlreadyRunning):
            run(seeded)
        other.execute(text(orchestrator.UNLOCK_SQL))
    run(seeded)


# I14
def test_stale_pending_proposals_go_and_decided_ones_are_not_ranked(client, auth, seeded):
    run(seeded)
    hiring = recommendations(seeded, Recommendation.category == "hiring")[0]
    assert hiring.payload["key"][-7:] == "2026-11"
    client.post(f"/api/v1/recommendations/{hiring.id}/decision",
                json={"decision": "rejected"}, headers=auth("md"))
    seeded.add(Recommendation(
        category="training", title="Old", description="Old", priority="low",
        run_id=seeded.scalar(select(AgentRun.id).where(AgentRun.agent == "workforce")),
        payload={"key": "training-old"}))
    seeded.commit()
    run(seeded)
    assert not recommendations(seeded, Recommendation.title == "Old")
    ranked = seeded.scalars(select(Finding).where(Finding.title == "Ranked recommendations")
                            .order_by(Finding.id.desc())).first()
    assert hiring.title not in ranked.payload["detail"]


# I15
def test_every_recommendation_cites_records(seeded):
    run(seeded)
    for row in recommendations(seeded, Recommendation.run_id.is_not(None)):
        assert sum(e["record_count"] for e in row.payload["evidence"]) > 0, row.title


# I16
def test_seeding_refuses_to_wipe_loaded_data(seeded):
    from app.db.seed.__main__ import ensure_safe

    with pytest.raises(SystemExit):
        ensure_safe(seeded, reset=False)
    ensure_safe(seeded, reset=True)


# I17
def test_approved_proposals_get_an_actual_result_once_data_exists(client, auth, seeded):
    run(seeded)
    row = next(r for r in recommendations(seeded, Recommendation.category == "sales_review")
               if r.payload.get("track"))
    client.post(f"/api/v1/recommendations/{row.id}/decision",
                json={"decision": "approved"}, headers=auth("md"))

    def outcome():
        items = get(client, auth, "/recommendations?status=approved").json()["items"]
        return next(i for i in items if i["id"] == row.id)

    assert outcome()["outcome"] is None and outcome()["tracked"]
    decision = seeded.scalars(select(Decision).where(Decision.recommendation_id == row.id)).one()
    decision.decided_at = datetime.fromisoformat("2026-09-15T10:00:00+05:30")
    seeded.commit()
    result = outcome()["outcome"]
    assert {"metric", "baseline", "predicted", "actual"} <= set(result)


# I18
def test_chat_explains_the_open_view_and_offers_the_report(client, auth):
    plain = chat(client, auth, "show sales").json()["answer"]
    explained = chat(client, auth, "explain this chart", context={"view": "/sales"}).json()
    assert explained["answer"] != plain and "funnel" in explained["answer"].lower()
    report = chat(client, auth, "download the sales report as csv").json()
    assert report["download"] == {"kind": "sales", "format": "csv"}
    refused = chat(client, auth, "download the finance report", "sales_manager").json()
    assert refused["download"] is None


# I20
def test_invented_numbers_from_the_model_are_not_shown(client, auth):
    class Inventing:
        available = True

        def generate(self, prompt):
            return "Conversion was 93.7% thanks to a new script."

    client.app.dependency_overrides[get_llm] = lambda: Inventing()
    body = client.post("/api/v1/chat", json={"message": "sales this month"},
                       headers=auth("md")).json()
    assert "93.7" not in body["answer"] and not body["used_llm"]


# left to judgment by the review: the design gives an analyst company and region totals only
def test_analyst_gets_no_team_rows(client, auth):
    body = get(client, auth, "/sales/summary", "analyst").json()
    assert body["teams"] == [] and body["kpis"]["cold_callers"]["value"] > 0
    assert "East Sales" not in get(client, auth, "/reports/sales", "analyst").text
    assert get(client, auth, "/sales/summary", "sales_manager").json()["teams"]
