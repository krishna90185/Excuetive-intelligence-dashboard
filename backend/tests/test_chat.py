import json
import time
from pathlib import Path

import pytest

from app.services.chatbot.intent import parse
from app.services.llm import NullLLM, get_llm

COMMANDS = json.loads((Path(__file__).parent / "chat_commands.json").read_text())


@pytest.fixture(autouse=True)
def no_model(client):
    client.app.dependency_overrides[get_llm] = lambda: NullLLM()


def ask(client, auth, message, role="md", context=None):
    return client.post("/api/v1/chat", json={"message": message, "context": context or {}},
                       headers=auth(role))


def test_fixed_command_set_routes_to_the_right_view(client, auth):
    assert len(COMMANDS) == 50
    wrong, slowest = [], 0.0
    for message, view in COMMANDS:
        started = time.perf_counter()
        body = ask(client, auth, message).json()
        slowest = max(slowest, time.perf_counter() - started)
        if body["view"] != view:
            wrong.append((message, view, body["view"]))
    print(f"routing: {50 - len(wrong)}/50 correct, slowest answer {slowest:.2f}s, wrong: {wrong}")
    assert len(wrong) <= 5 and slowest < 15


def test_filters_are_applied():
    from datetime import date

    found = parse("Show South region cold callers this month", date(2026, 12, 26), {})
    assert (found.view, found.region) == ("/sales", "SOUTH")
    assert (found.start, found.end) == (date(2026, 12, 1), date(2026, 12, 26))


def test_follow_up_keeps_the_earlier_filters(client, auth):
    first = ask(client, auth, "show south sales last month").json()
    second = ask(client, auth, "which leads are stalled?",
                 context={"view": first["view"], "filters": first["filters"]}).json()
    assert second["filters"] == first["filters"]


def test_why_conversions_fell_is_grounded(client, auth):
    body = ask(client, auth, "Why did conversions fall last month?").json()
    assert "South India" in body["answer"] and body["evidence"]


def test_restricted_questions_are_refused(client, auth):
    body = ask(client, auth, "what is our cash position?", role="sales_manager").json()
    assert body["view"] is None and "INR" not in body["answer"]
    people = ask(client, auth, "which leads are stalled?", role="analyst").json()
    assert people["view"] is None


def test_missing_data_is_stated(client, auth):
    body = ask(client, auth, "show revenue for January 2020").json()
    assert "no data" in body["answer"].lower()


def test_long_or_empty_messages_are_rejected(client, auth):
    assert ask(client, auth, "").status_code == 422
    assert ask(client, auth, "x" * 501).status_code == 422


def test_the_word_spending_is_not_read_as_pending():
    from datetime import date

    assert parse("any unusual spending?", date(2026, 12, 26), {}).view == "/finance"
