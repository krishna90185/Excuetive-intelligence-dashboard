from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.common import as_of, metric_json, period_json, period_params, plain
from app.db.models.finance import Expense, Income
from app.db.models.governance import Recommendation
from app.db.models.org import User
from app.db.session import get_session
from app.security.deps import require
from app.security.permissions import areas, may_view
from app.services import finance, metrics, sales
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
    functions = {"active_employees": metrics.active_employees,
                 "calls_made": metrics.calls_made, "conversion_rate": metrics.conversion_rate}
    if commercial:
        functions = {"revenue": metrics.revenue, **functions}
    if "finance" in allowed:
        functions["total_spend"] = metrics.total_spend
    kpis = {}
    for name, function in functions.items():
        current, earlier = function(db, period), function(db, before)
        change = None
        if current.value is not None and earlier.value:
            change = round(float((current.value - earlier.value) / earlier.value * 100), 1)
        kpis[name] = {**metric_json(current), "previous": plain(earlier.value),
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
    alerts = alerts_for(db, as_of(db), allowed)
    return {
        "period": period_json(period), "comparison_period": period_json(before),
        "kpis": kpis, "open_alerts": len(alerts), "alerts": alerts, "trend": trend,
        "regions": plain(sales.conversion_by_region(db, period)) if commercial else [],
        "recommendations": [
            {"id": r.id, "title": r.title, "category": r.category, "priority": r.priority}
            for r in recommendations[:5]
        ],
    }
