"""Brand reach against target, and the room left in the publicity budget."""

from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.finance import Budget, Expense
from app.db.models.publicity import BrandReach, PublicityActivity
from app.db.models.sales import Region
from app.services.periods import add_months, month_end


def reach_by_region(db: Session, as_of: date) -> list[dict]:
    month = as_of.replace(day=1)
    months = [add_months(month, -i) for i in range(5, -1, -1)]
    rows = []
    for region in db.scalars(select(Region).order_by(Region.id)):
        history = db.scalars(select(BrandReach).where(
            BrandReach.region_id == region.id, BrandReach.month.in_(months))
            .order_by(BrandReach.month)).all()
        if not history:
            continue
        latest = history[-1]
        rows.append({
            "region_id": region.id, "region": region.code, "region_name": region.name,
            "month": latest.month, "reach": latest.reach, "target_reach": latest.target_reach,
            "gap": max(latest.target_reach - latest.reach, 0),
            "change_percent": round((latest.reach - history[0].reach) / history[0].reach * 100, 1),
            "trend": [{"month": h.month, "reach": h.reach} for h in history],
            "record_ids": [h.id for h in history],
        })
    return rows


def budget_room(db: Session, as_of: date) -> dict:
    month = as_of.replace(day=1)
    budget = db.scalar(select(func.coalesce(func.sum(Budget.amount), 0)).where(
        Budget.category == "publicity", Budget.month == month))
    spent = db.scalar(select(func.coalesce(func.sum(Expense.amount), 0)).where(
        Expense.category == "publicity",
        Expense.expense_date.between(month, month_end(month))))
    return {"month": month, "budget": budget, "spent": spent, "room": max(budget - spent, 0)}


def cost_per_reach(db: Session, as_of: date) -> float:
    """Average publicity spend per person reached over the last twelve months."""
    start = add_months(as_of.replace(day=1), -11)
    spend = db.scalar(select(func.coalesce(func.sum(Expense.amount), 0)).where(
        Expense.category == "publicity", Expense.expense_date.between(start, as_of)))
    reach = db.scalar(select(func.coalesce(func.sum(BrandReach.reach), 0)).where(
        BrandReach.month.between(start, as_of)))
    return float(spend) / reach if reach else 0.0


def activities(db: Session, as_of: date) -> list[dict]:
    start = add_months(as_of.replace(day=1), -5)
    rows = db.execute(
        select(PublicityActivity, Region.name, Expense.amount)
        .join(Region, Region.id == PublicityActivity.region_id)
        .outerjoin(Expense, Expense.id == PublicityActivity.expense_id)
        .where(PublicityActivity.activity_date.between(start, as_of))
        .order_by(PublicityActivity.activity_date.desc(), PublicityActivity.id))
    return [{"id": a.id, "name": a.name, "date": a.activity_date, "region_name": region,
             "amount": amount} for a, region, amount in rows]
