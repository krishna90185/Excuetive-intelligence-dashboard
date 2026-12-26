from datetime import date

import pytest

from app.security.permissions import ALL_AREAS
from app.services import simulator
from app.services.alerts import alerts_for
from app.services.metrics import Period


def test_more_budget_means_more_leads_with_diminishing_returns(seeded):
    base = simulator.scenario(seeded, "search", None, None)
    current = base["current_monthly_budget"]
    double = simulator.scenario(seeded, "search", None, current * 2)
    assert base["difference"]["leads"] == 0
    assert 0 < double["difference"]["leads"] < double["baseline"]["leads"]
    assert double["warnings"] and double["assumptions"] and double["limitations"]
    low, high = double["scenario"]["leads_range"]
    assert low <= double["scenario"]["leads"] <= high


def test_zero_budget_gives_zero_leads(seeded):
    assert simulator.scenario(seeded, "search", None, 0)["scenario"]["leads"] == 0


def test_simulator_api_checks_input_and_role(client, auth):
    body = {"channel": "search", "proposed_monthly_budget": -1}
    assert client.post("/api/v1/simulator", json=body, headers=auth("md")).status_code == 422
    body = {"channel": "nope", "proposed_monthly_budget": 1}
    assert client.post("/api/v1/simulator", json=body, headers=auth("md")).status_code == 422
    body = {"channel": "search", "proposed_monthly_budget": 100000}
    assert client.post("/api/v1/simulator", json=body,
                       headers=auth("analyst")).status_code == 403


def test_forecast_separates_actuals_from_estimates(client, auth):
    body = client.get("/api/v1/forecasts/sales", headers=auth("md")).json()
    assert body["actual"][-1]["month"] == "2026-11-01"
    assert [f["month"] for f in body["forecast"]][0] == "2026-12-01"
    assert len(body["forecast"]) == 6 and body["estimate"] is True
    assert all(f["low"] <= f["value"] <= f["high"] for f in body["forecast"])
    assert body["backtest"]["mean_absolute_percent_error"] >= 0 and body["limitations"]
    assert client.get("/api/v1/forecasts/cash",
                      headers=auth("sales_manager")).status_code == 403


def test_alerts_cover_conversions_and_spending(seeded):
    titles = " ".join(a["title"] for a in alerts_for(seeded, date(2026, 12, 26), set(ALL_AREAS)))
    assert "South India" in titles and "events" in titles
    assert alerts_for(seeded, date(2026, 12, 26), {"overview"}) == []
    assert Period(date(2026, 1, 1), date(2026, 1, 1))


@pytest.mark.parametrize("kind", ["overview", "sales", "workforce", "finance", "marketing",
                                  "publicity", "recommendations"])
def test_reports_download_in_both_formats(client, auth, kind):
    csv = client.get(f"/api/v1/reports/{kind}", params={"format": "csv"}, headers=auth("md"))
    assert csv.status_code == 200 and "Generated at" in csv.text and "Period" in csv.text
    pdf = client.get(f"/api/v1/reports/{kind}", params={"format": "pdf"}, headers=auth("md"))
    assert pdf.content.startswith(b"%PDF")


def test_reports_respect_roles(client, auth):
    assert client.get("/api/v1/reports/finance", headers=auth("analyst")).status_code == 403
    sales = client.get("/api/v1/reports/sales", headers=auth("analyst")).text
    assert "Employee" not in sales


def test_spreadsheet_formulas_are_neutralised():
    from app.services.reports import safe_cell

    assert safe_cell("=1+1") == "'=1+1" and safe_cell(-5) == -5
