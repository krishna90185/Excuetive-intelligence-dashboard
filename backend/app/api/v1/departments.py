"""Sales, workforce, finance, marketing and publicity views."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.common import as_of, metric_json, period_json, period_params, plain
from app.db.models.org import Employee, Team, User
from app.db.models.sales import Region
from app.db.session import get_session
from app.security.deps import department_scope, require
from app.security.permissions import areas
from app.services import finance, marketing, metrics, publicity, sales, workforce
from app.services.metrics import Period

router = APIRouter()


def region_id_for(db: Session, code: str | None) -> int | None:
    if not code:
        return None
    region = db.scalars(select(Region).where(Region.code == code.upper())).first()
    if not region:
        raise HTTPException(422, f"Unknown region {code}")
    return region.id


@router.get("/sales/summary", tags=["sales"])
def sales_summary(period: Period = Depends(period_params), region: str | None = None,
                  user: User = Depends(require("sales")),
                  db: Session = Depends(get_session)) -> dict:
    region_id = region_id_for(db, region)
    teams = sales.teams(db, period, region_id)
    calls = sum(t["calls"] for t in teams)
    callers = sum(t["people"] for t in teams)
    revenue = metrics.revenue(db, period, region_id)
    conversion = metrics.conversion_rate(db, period, region_id)
    calls_metric = metrics.calls_made(db, period, region_id=region_id)
    body = {
        "period": period_json(period), "region": region,
        "kpis": {
            "revenue": metric_json(revenue),
            "conversion_rate": metric_json(conversion),
            "calls_made": metric_json(calls_metric),
            "cold_callers": {"value": callers, "unit": "employees",
                             "definition": "Sales employees in the teams shown"},
            "calls_per_person": {"value": round(calls / callers, 1) if callers else None,
                                 "unit": "calls", "definition": "Calls divided by callers"},
        },
        "funnel": sales.funnel(db, period, region_id),
        "teams": teams if "sales_people" in areas(user) else [],
        "regions": sales.conversion_by_region(db, period),
        "loss_reasons": sales.loss_reasons(db, period, region_id),
    }
    return plain(body)


@router.get("/sales/teams/{team_id}/employees", tags=["sales"])
def team_employees(team_id: int, period: Period = Depends(period_params), region: str | None = None,
                   user: User = Depends(require("sales_people")),
                   db: Session = Depends(get_session)) -> dict:
    team = db.get(Team, team_id)
    if not team:
        raise HTTPException(404, "No such team")
    region_id = region_id_for(db, region)
    return plain({"team": team.name, "period": period_json(period),
                  "funnel": sales.funnel(db, period, region_id, team_id),
                  "items": sales.employees(db, period, team_id, region_id)})


@router.get("/sales/employees/{employee_id}", tags=["sales"])
def one_employee(employee_id: int, period: Period = Depends(period_params),
                 region: str | None = None,
                 user: User = Depends(require("sales_people")),
                 db: Session = Depends(get_session)) -> dict:
    person = db.get(Employee, employee_id)
    if not person or person.team_id is None:
        raise HTTPException(404, "No such sales employee")
    region_id = region_id_for(db, region)
    row = next((r for r in sales.employees(db, period, person.team_id, region_id)
                if r["employee_id"] == employee_id), None)
    if row is None:
        raise HTTPException(404, "This person has no activity in that region and period")
    mine = [s for s in sales.stalled(db, as_of(db), region_id, person.team_id)
            if s["employee_id"] == employee_id]
    return plain({"employee": row, "period": period_json(period), "stalled": mine})


@router.get("/sales/stalled", tags=["sales"])
def stalled_leads(region: str | None = None, limit: int = Query(50, ge=1, le=200),
                  offset: int = Query(0, ge=0), user: User = Depends(require("sales_people")),
                  db: Session = Depends(get_session)) -> dict:
    rows = sales.stalled(db, as_of(db), region_id_for(db, region))
    return plain({"total": len(rows), "limit": limit, "offset": offset,
                  "items": rows[offset:offset + limit]})


@router.get("/workforce/summary", tags=["workforce"])
def workforce_summary(period: Period = Depends(period_params),
                      user: User = Depends(require("workforce")),
                      db: Session = Depends(get_session)) -> dict:
    rows = workforce.employees(db, period, department_scope(user))
    due = sum(r["tasks_due"] for r in rows)
    rates = [r["attendance_rate"] for r in rows if r["attendance_rate"] is not None]
    return plain({
        "period": period_json(period),
        "kpis": {
            "headcount": len(rows),
            "attendance_rate": round(float(sum(rates)) / len(rates), 2) if rates else None,
            "on_time_rate": metrics.percent(sum(r["tasks_on_time"] for r in rows), due),
            "open_tasks": sum(r["open_tasks"] for r in rows),
        },
        "departments": workforce.headcount_by_department(rows),
        "groups": [{k: v for k, v in g.items() if k != "employee_ids"}
                   for g in workforce.groups(rows)],
    })


@router.get("/workforce/employees", tags=["workforce"])
def workforce_employees(period: Period = Depends(period_params),
                        user: User = Depends(require("workforce")),
                        db: Session = Depends(get_session)) -> dict:
    return plain({"period": period_json(period),
                  "items": workforce.employees(db, period, department_scope(user))})


@router.get("/finance/summary", tags=["finance"])
def finance_summary(period: Period = Depends(period_params),
                    user: User = Depends(require("finance")),
                    db: Session = Depends(get_session)) -> dict:
    income = finance.income_by_category(db, period)
    spend = metrics.total_spend(db, period)
    unusual = [{**f, "record_ids": f["record_ids"][:100]}
               for f in finance.unusual_spending(db, period)]
    return plain({
        "period": period_json(period),
        "kpis": {
            "income": sum(i["amount"] for i in income),
            "total_spend": metric_json(spend),
            "cash_position": metric_json(metrics.cash_position(db, period.end)),
            "outstanding_payments": finance.outstanding_payments(db, period.end),
        },
        "income": income,
        "expenses": finance.expense_by_category(db, period),
        "budget_variance": finance.budget_variance(db, period),
        "unusual_spending": unusual,
    })


@router.get("/marketing/summary", tags=["marketing"])
def marketing_summary(period: Period = Depends(period_params), region: str | None = None,
                      user: User = Depends(require("marketing")),
                      db: Session = Depends(get_session)) -> dict:
    region_id = region_id_for(db, region)
    campaigns = [c for c in marketing.campaigns(db, period)
                 if region is None or region_id is None or c["region"] == region.upper()]
    channels = marketing.rollup(campaigns, "channel", "channel_name")
    body = {
        "region": region, "period": period_json(period), "attribution": marketing.ATTRIBUTION,
        "channels": channels, "campaigns": sorted(campaigns, key=lambda r: -r["revenue"]),
        "unattributed": marketing.unattributed(db, period, region_id),
    }
    if "marketing_spend" in areas(user):
        body["money"] = finance.department_money(db, period, "MARKETING")
    if "marketing_spend" not in areas(user):
        body["channels"] = marketing.without_spend(channels)
        body["campaigns"] = marketing.without_spend(body["campaigns"])
    return plain(body)


@router.get("/marketing/regions", tags=["marketing"])
def marketing_regions(period: Period = Depends(period_params),
                      user: User = Depends(require("marketing")),
                      db: Session = Depends(get_session)) -> dict:
    rows = marketing.regions(db, period)
    if "marketing_spend" not in areas(user):
        rows = marketing.without_spend(rows)
    return plain({"period": period_json(period), "items": rows})


@router.get("/marketing/regions/{code}", tags=["marketing"])
def marketing_region(code: str, period: Period = Depends(period_params),
                     user: User = Depends(require("marketing")),
                     db: Session = Depends(get_session)) -> dict:
    region_id = region_id_for(db, code)
    campaigns = [c for c in marketing.campaigns(db, period) if c["region"] == code.upper()]
    summary = next(r for r in marketing.regions(db, period) if r["region_id"] == region_id)
    channels = marketing.rollup(campaigns, "channel", "channel_name")
    reach = next((r for r in publicity.reach_by_region(db, period.end)
                  if r["region_id"] == region_id), None)
    if "marketing_spend" not in areas(user):
        summary, = marketing.without_spend([summary])
        channels, campaigns = marketing.without_spend(channels), marketing.without_spend(campaigns)
    return plain({"period": period_json(period), "summary": summary, "channels": channels,
                  "campaigns": campaigns,
                  "brand_reach": reach if "publicity" in areas(user) else None})


@router.get("/publicity/summary", tags=["publicity"])
def publicity_summary(user: User = Depends(require("publicity")),
                      db: Session = Depends(get_session)) -> dict:
    today = as_of(db)
    return plain({
        "as_of": today, "reach": publicity.reach_by_region(db, today),
        "budget": publicity.budget_room(db, today),
        "activities": publicity.activities(db, today),
    })
