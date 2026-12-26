import pytest
from sqlalchemy import select

from app.agents import orchestrator
from app.db.models.governance import AuditEvent, Decision, Recommendation
from app.services.llm import NullLLM


@pytest.fixture
def ran(seeded):
    orchestrator.run_all(seeded, NullLLM())
    return seeded


def pending(db, category):
    return db.scalars(select(Recommendation).where(
        Recommendation.category == category, Recommendation.status == "pending")).first()


def decide(client, auth, role, rec_id, decision="approved"):
    return client.post(f"/api/v1/recommendations/{rec_id}/decision",
                       json={"decision": decision, "note": "ok"}, headers=auth(role))


def test_md_approves_and_it_is_recorded(client, auth, ran):
    row = pending(ran, "hiring")
    assert decide(client, auth, "md", row.id).json()["status"] == "approved"
    assert ran.scalars(select(Decision).where(Decision.recommendation_id == row.id)).one()
    assert ran.scalars(select(AuditEvent).where(AuditEvent.action == "decision")).first()


def test_a_decided_item_cannot_be_decided_again(client, auth, ran):
    row = pending(ran, "hiring")
    decide(client, auth, "md", row.id, "rejected")
    assert decide(client, auth, "md", row.id).status_code == 409


def test_only_the_md_decides_budgets(client, auth, ran):
    row = pending(ran, "marketing_budget")
    assert decide(client, auth, "marketing_manager", row.id).status_code == 403
    assert decide(client, auth, "finance_manager", row.id).status_code == 403


def test_lists_show_only_what_the_role_may_see(client, auth, ran):
    seen = client.get("/api/v1/recommendations", headers=auth("sales_manager")).json()["items"]
    assert seen and {r["category"] for r in seen} <= {"sales_review", "training"}
    none = client.get("/api/v1/recommendations", headers=auth("analyst")).json()["items"]
    assert none == []


def test_past_decisions_show_predicted_against_actual(client, auth):
    items = client.get("/api/v1/recommendations", params={"status": "approved"},
                       headers=auth("md")).json()["items"]
    assert any(r["outcome"] and r["outcome"]["actual"] is not None for r in items)


def test_agent_outputs_are_restricted(client, auth, ran):
    mine = client.get("/api/v1/agents", headers=auth("sales_manager")).json()["items"]
    by_name = {a["agent"]: a for a in mine}
    assert by_name["sales"]["findings"] and by_name["finance"]["findings"] is None
    assert client.post("/api/v1/agents/run", headers=auth("sales_manager")).status_code == 403


def test_only_one_agent_run_starts_at_a_time(client, auth):
    from app.api.v1 import agents

    client.app.dependency_overrides[agents.get_runner] = lambda: lambda: None
    try:
        assert client.post("/api/v1/agents/run", headers=auth("md")).status_code == 202
        assert client.post("/api/v1/agents/run", headers=auth("md")).status_code == 409
    finally:
        agents._running.release()


def test_websocket_needs_a_token_and_then_receives_events(client, auth):
    from starlette.websockets import WebSocketDisconnect

    from app.services import events

    with client.websocket_connect("/api/v1/ws") as socket:
        socket.send_text("rubbish")
        with pytest.raises(WebSocketDisconnect):
            socket.receive_json()
    with client.websocket_connect("/api/v1/ws") as socket:
        socket.send_text(auth("md")["Authorization"].split()[1])
        assert socket.receive_json() == {"type": "ready"}
        events.publish({"type": "agent", "agent": "sales"})
        assert socket.receive_json()["agent"] == "sales"
