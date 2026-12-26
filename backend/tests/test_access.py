import pytest

ROLES = ["md", "finance_manager", "sales_manager", "marketing_manager", "hr_manager",
         "department_manager", "analyst"]

ALLOWED = {
    "/api/v1/overview": set(ROLES),
    "/api/v1/finance/summary": {"md", "finance_manager"},
    "/api/v1/sales/summary": {"md", "sales_manager", "analyst"},
    "/api/v1/sales/teams/1/employees": {"md", "sales_manager"},
    "/api/v1/sales/stalled": {"md", "sales_manager"},
    "/api/v1/workforce/summary": {"md", "hr_manager", "department_manager"},
    "/api/v1/workforce/employees": {"md", "hr_manager", "department_manager"},
    "/api/v1/marketing/summary": {"md", "finance_manager", "marketing_manager", "analyst"},
    "/api/v1/marketing/regions": {"md", "finance_manager", "marketing_manager", "analyst"},
    "/api/v1/publicity/summary": {"md", "finance_manager", "marketing_manager"},
    "/api/v1/audit": {"md"},
}


@pytest.mark.parametrize("path", ALLOWED)
def test_only_the_right_roles_get_in(client, auth, path):
    got = {role for role in ROLES if client.get(path, headers=auth(role)).status_code == 200}
    assert got == ALLOWED[path]


def test_no_token_is_rejected(client):
    assert client.get("/api/v1/overview").status_code == 401


def test_analyst_sees_no_spend_and_no_names(client, auth):
    overview = client.get("/api/v1/overview", headers=auth("analyst")).json()
    assert "total_spend" not in overview["kpis"]
    marketing = client.get("/api/v1/marketing/summary", headers=auth("analyst")).text
    assert '"spend"' not in marketing and '"roi' not in marketing
    sales = client.get("/api/v1/sales/summary", headers=auth("analyst")).json()
    assert "employees" not in sales


def test_hr_never_sees_pay(client, auth):
    assert "cost" not in client.get("/api/v1/workforce/employees", headers=auth("hr_manager")).text


def test_department_manager_sees_only_their_department(client, auth):
    body = client.get("/api/v1/workforce/employees", headers=auth("department_manager")).json()
    assert {row["department"] for row in body["items"]} == {"Publicity and Funding"}


@pytest.mark.parametrize("role", ["hr_manager", "department_manager"])
def test_roles_without_sales_or_finance_see_no_revenue(client, auth, role):
    body = client.get("/api/v1/overview", headers=auth(role)).json()
    assert "revenue" not in body["kpis"] and body["regions"] == []
    assert all("revenue" not in month for month in body["trend"])
