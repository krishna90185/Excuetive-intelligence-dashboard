"""Requirements checked against the blueprint after the screens were built."""

from sqlalchemy import select

from app.agents import orchestrator
from app.db.models.publicity import Document
from app.services import documents
from app.services.llm import NullLLM, get_llm


def test_documents_are_searchable_with_pgvector(seeded):
    assert all(v is not None for v in seeded.scalars(select(Document.embedding)))
    best = documents.search(seeded, "what employee activity is monitored?", kind="policy")[0]
    assert best.title == "Employee monitoring notice"


def test_chat_answers_policy_questions_from_the_document(client, auth):
    client.app.dependency_overrides[get_llm] = lambda: NullLLM()
    body = client.post("/api/v1/chat", json={"message": "What is monitored about employees?"},
                       headers=auth("sales_manager")).json()
    assert "work records" in body["answer"] and body["evidence"][0]["source"] == "documents"


def test_marketing_findings_cite_the_regional_research_note(seeded):
    orchestrator.run_all(seeded, NullLLM())
    from app.db.models.governance import Recommendation

    row = seeded.scalars(select(Recommendation).where(
        Recommendation.category == "campaign_strategy")).first()
    assert any(e["source"] == "documents" for e in row.payload["evidence"])


def test_overview_has_department_summaries_without_leaking_spend(client, auth):
    md = client.get("/api/v1/overview", headers=auth("md")).json()["departments"]
    assert sum(d["headcount"] for d in md) == 60 and all("spend" in d for d in md)
    hr = client.get("/api/v1/overview", headers=auth("hr_manager")).json()["departments"]
    assert hr and all("spend" not in d for d in hr)


def test_marketing_shows_budget_and_payments(client, auth):
    body = client.get("/api/v1/marketing/summary", headers=auth("md")).json()
    money = body["money"]
    assert money["budget"] > 0 and money["paid"] + money["unpaid"] == money["spent"]
    analyst = client.get("/api/v1/marketing/summary", headers=auth("analyst")).json()
    assert "money" not in analyst


def test_repeated_wrong_passwords_are_slowed_down(client):
    from app.security import throttle

    throttle.reset("md@example.test")
    try:
        body = {"email": "md@example.test", "password": "wrong"}
        codes = [client.post("/api/v1/auth/login", json=body).status_code for _ in range(6)]
        assert codes == [401] * 5 + [429]
    finally:
        throttle.reset("md@example.test")


def test_scheduled_job_runs_the_agents():
    from app.worker import WorkerSettings, run_agents_job

    assert WorkerSettings.cron_jobs and run_agents_job in WorkerSettings.functions
