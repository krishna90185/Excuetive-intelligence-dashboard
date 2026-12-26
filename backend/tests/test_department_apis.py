from datetime import date

from sqlalchemy import select

from app.db.models.governance import AuditEvent
from app.services import metrics

NOVEMBER = metrics.Period(date(2026, 11, 1), date(2026, 11, 30))
RANGE = {"from": "2026-11-01", "to": "2026-11-30"}


def test_overview_matches_the_source_records(client, auth, seeded):
    kpis = client.get("/api/v1/overview", params=RANGE, headers=auth("md")).json()["kpis"]
    assert kpis["revenue"]["value"] == float(metrics.revenue(seeded, NOVEMBER).value)
    assert kpis["total_spend"]["value"] == float(metrics.total_spend(seeded, NOVEMBER).value)
    assert kpis["calls_made"]["value"] == float(metrics.calls_made(seeded, NOVEMBER).value)
    assert kpis["active_employees"]["value"] == 60
    assert kpis["revenue"]["definition"] and kpis["revenue"]["evidence"][0]["record_count"] > 0
    assert len(kpis["calls_made"]["evidence"][0]["record_ids"]) <= 100


def test_period_defaults_to_the_data_month(client, auth):
    body = client.get("/api/v1/overview", headers=auth("md")).json()
    assert body["period"] == {"from": "2026-12-01", "to": "2026-12-26"}


def test_backwards_period_is_a_validation_error(client, auth):
    r = client.get("/api/v1/overview", params={"from": "2026-12-01", "to": "2026-01-01"},
                   headers=auth("md"))
    assert r.status_code == 422


def test_team_totals_add_up_to_the_company(client, auth):
    body = client.get("/api/v1/sales/summary", params=RANGE, headers=auth("md")).json()
    assert round(sum(t["revenue"] for t in body["teams"]), 2) == body["kpis"]["revenue"]["value"]
    assert sum(t["calls"] for t in body["teams"]) == body["kpis"]["calls_made"]["value"]


def test_marketing_revenue_including_unattributed_reconciles(client, auth, seeded):
    body = client.get("/api/v1/marketing/summary", params=RANGE, headers=auth("md")).json()
    total = sum(c["revenue"] for c in body["channels"]) + body["unattributed"]["revenue"]
    assert round(total, 2) == float(metrics.revenue(seeded, NOVEMBER).value)


def test_finance_flags_the_events_overspend(client, auth):
    body = client.get("/api/v1/finance/summary", params=RANGE, headers=auth("md")).json()
    flag = next(x for x in body["unusual_spending"] if x["category"] == "events")
    assert flag["month"] == "2026-11-01" and flag["amount"] > 2 * flag["baseline"]


def test_reading_finance_is_audited(client, auth, seeded):
    client.get("/api/v1/finance/summary", headers=auth("finance_manager"))
    assert seeded.scalars(select(AuditEvent).where(AuditEvent.entity == "finance")).first()
