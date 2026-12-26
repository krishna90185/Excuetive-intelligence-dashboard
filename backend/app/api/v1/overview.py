from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.common import as_of, metric_json, period_json, period_params, plain
from app.db.models.finance import Company, Expense, Income
from app.db.models.governance import Recommendation
from app.db.models.org import Department, User
from app.db.session import get_session
from app.security.deps import department_scope, require
from app.security.permissions import areas, may_view
from app.services import finance, metrics, sales, workforce
from app.services.alerts import alerts_for
from app.services.periods import add_months, previous

router = APIRouter(prefix="/overview", tags=["overview"])

PRIORITY = {"high": 0, "medium": 1, "low": 2}


@router.get("")
def overview(period: metrics.Period = Depends(period_params),
             user: User = Depends(require("overview")),
             db: Session = Depends(get_session)) -> dict:
    allowed = areas(user)
    before = previous(period)
    commercial = bool(allowed & {"finance", "sales", "marketing"})
    scope = department_scope(user)
    opened = db.scalars(select(Company.opening_date)).one()
    comparable = before.start >= opened
    functions = {"active_employees": lambda db, p: metrics.active_employees(db, p, scope)}
    if scope is None or db.get(Department, scope).code == "SALES":
        functions |= {"calls_made": metrics.calls_made, "conversion_rate": metrics.conversion_rate}
    if commercial:
        functions = {"revenue": metrics.revenue, **functions}
    if "finance" in allowed:
        functions["total_spend"] = metrics.total_spend
    kpis = {}
    for name, function in functions.items():
        current = function(db, period)
        earlier = function(db, before) if comparable else None
        change = None
        if current.value is not None and earlier and earlier.value:
            change = round(float((current.value - earlier.value) / earlier.value * 100), 1)
        kpis[name] = {**metric_json(current), "previous": plain(earlier.value) if earlier else None,
                      "change_percent": change}

    end_month = period.end.replace(day=1)
    months = [add_months(end_month, -i) for i in range(11, -1, -1)]
    trend = [{"month": m.isoformat()} for m in months]
    if commercial:
        for row, value in zip(trend, finance.monthly_series(
                db, Income.received_on, Income.amount, months,
                Income.category == "sales_revenue"), strict=True):
            row["revenue"] = float(value)
    if "finance" in allowed:
        for row, value in zip(trend, finance.monthly_series(
                db, Expense.expense_date, Expense.amount, months), strict=True):
            row["spend"] = float(value)

    recommendations = [
        r for r in db.scalars(select(Recommendation).where(Recommendation.status == "pending"))
        if may_view(user, r.category, r.payload.get("department_id"))
    ]
    recommendations.sort(key=lambda r: (PRIORITY[r.priority], r.id))
    alerts = alerts_for(db, as_of(db), allowed, scope)
    rows = workforce.employees(db, period, scope)
    spent = {}
    if "finance" in allowed:
        for line in finance.budget_variance(db, period):
            spent[line["department"]] = spent.get(line["department"], 0) + line["actual"]
    departments = []
    for item in workforce.headcount_by_department(rows):
        members = [r for r in rows if r["department"] == item["department"]]
        item["on_time_rate"] = plain(metrics.percent(
            sum(m["tasks_on_time"] for m in members), sum(m["tasks_due"] for m in members)))
        if "finance" in allowed:
            item["spend"] = float(spent.get(item["department"], 0))
        departments.append(item)
    return {
        "departments": departments,
        "period": period_json(period),
        "comparison_period": period_json(before) if comparable else None,
        "kpis": kpis, "open_alerts": len(alerts), "alerts": alerts, "trend": trend,
        "regions": plain(sales.conversion_by_region(db, period)) if commercial else [],
        "recommendations": [
            {"id": r.id, "title": r.title, "category": r.category, "priority": r.priority}
            for r in recommendations[:5]
        ],
    }
