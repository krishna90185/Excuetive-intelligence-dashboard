"""Income, spending, budgets and payments. Read only: nothing here moves money."""

from datetime import date
from decimal import Decimal

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.finance import Budget, Company, Expense, Income, Payment
from app.db.models.org import Department
from app.services.metrics import Period, cash_position
from app.services.periods import add_months, month_end

UNUSUAL_MULTIPLE = Decimal("2")
UNUSUAL_HISTORY_MONTHS = 6


def _by(db: Session, key, amount, when, period: Period) -> list[dict]:
    rows = db.execute(select(key, func.sum(amount)).where(when.between(period.start, period.end))
                      .group_by(key).order_by(func.sum(amount).desc()))
    return [{"category": category, "amount": total} for category, total in rows]


def income_by_category(db: Session, period: Period) -> list[dict]:
    return _by(db, Income.category, Income.amount, Income.received_on, period)


def expense_by_category(db: Session, period: Period) -> list[dict]:
    return _by(db, Expense.category, Expense.amount, Expense.expense_date, period)


def budget_variance(db: Session, period: Period) -> list[dict]:
    """Whole months touched by the period: budgets are monthly."""
    first, last = period.start.replace(day=1), month_end(period.end)
    planned = {(d, c): v for d, c, v in db.execute(
        select(Budget.department_id, Budget.category, func.sum(Budget.amount))
        .where(Budget.month.between(first, last))
        .group_by(Budget.department_id, Budget.category))}
    actual = {(d, c): v for d, c, v in db.execute(
        select(Expense.department_id, Expense.category, func.sum(Expense.amount))
        .where(Expense.expense_date.between(first, last))
        .group_by(Expense.department_id, Expense.category))}
    names = dict(db.execute(select(Department.id, Department.name)).all())
    rows = []
    for key in sorted(set(planned) | set(actual)):
        budget, spent = planned.get(key, Decimal(0)), actual.get(key, Decimal(0))
        rows.append({"department_id": key[0], "department": names[key[0]], "category": key[1],
                     "budget": budget, "actual": spent, "variance": spent - budget,
                     "variance_percent": round(float((spent - budget) / budget * 100), 1)
                     if budget else None})
    return rows


def monthly_series(db: Session, column, amount, months: list[date], *where) -> list[Decimal]:
    bucket = func.date_trunc("month", column)
    found = {m.date(): total for m, total in db.execute(
        select(bucket, func.sum(amount)).where(
            column.between(months[0], month_end(months[-1])), *where).group_by(bucket))}
    return [found.get(m, Decimal(0)) for m in months]


def unusual_spending(db: Session, period: Period) -> list[dict]:
    """A month's category spend at least twice its average over the previous six months."""
    flags = []
    month = period.start.replace(day=1)
    categories = list(db.scalars(select(Expense.category).distinct().order_by(Expense.category)))
    opened = db.scalar(select(Company.opening_date))
    while month <= period.end:
        history = [add_months(month, -i) for i in range(UNUSUAL_HISTORY_MONTHS, 0, -1)]
        if opened and history[0] < opened.replace(day=1):
            month = add_months(month, 1)  # not enough history to say what is usual
            continue
        for category in categories:
            values = monthly_series(db, Expense.expense_date, Expense.amount, [*history, month],
                                    Expense.category == category)
            baseline = sum(values[:-1]) / UNUSUAL_HISTORY_MONTHS
            if baseline and values[-1] >= UNUSUAL_MULTIPLE * baseline:
                ids = list(db.scalars(select(Expense.id).where(
                    Expense.category == category,
                    Expense.expense_date.between(month, month_end(month)))))
                flags.append({
                    "month": month, "category": category, "amount": values[-1],
                    "baseline": round(baseline, 2),
                    "explanation": f"{category} spend was {float(values[-1] / baseline):.1f} times "
                                   f"its average over the previous {UNUSUAL_HISTORY_MONTHS} months",
                    "record_ids": ids,
                })
        month = add_months(month, 1)
    return flags


def outstanding_payments(db: Session, as_of: date) -> dict:
    paid = (select(Payment.expense_id, func.sum(Payment.amount).label("paid"))
            .where(Payment.paid_on <= as_of).group_by(Payment.expense_id).subquery())
    owed = Expense.amount - func.coalesce(paid.c.paid, 0)
    count, total = db.execute(
        select(func.count(Expense.id), func.coalesce(func.sum(owed), 0))
        .outerjoin(paid, paid.c.expense_id == Expense.id)
        .where(Expense.expense_date <= as_of, owed > 0)).one()
    return {"count": count, "amount": total}


def affordability(db: Session, monthly_amount: float, as_of: date) -> dict:
    """Can a new monthly commitment be met? Compares it with recent net cash flow."""
    months = [add_months(as_of.replace(day=1), -i) for i in range(6, 0, -1)]
    income = sum(monthly_series(db, Income.received_on, Income.amount, months)) / 6
    paid = sum(monthly_series(db, Payment.paid_on, Payment.amount, months)) / 6
    surplus = float(income - paid)
    cash = float(cash_position(db, as_of).value)
    reserve = float(paid) * 3
    affordable = monthly_amount <= max(surplus, 0) * 0.5 and cash >= reserve
    return {
        "affordable": affordable, "monthly_amount": round(monthly_amount, 2),
        "average_monthly_surplus": round(surplus, 2), "cash": round(cash, 2),
        "required_reserve": round(reserve, 2),
        "rule": "Affordable when the amount is at most half the average monthly surplus of the "
                "last six months and cash covers three months of payments",
    }


def department_money(db: Session, period: Period, code: str) -> dict:
    """Budget, spending and payments of one department, for whole months."""
    first, last = period.start.replace(day=1), month_end(period.end)
    department = db.scalar(select(Department.id).where(Department.code == code))
    budget = db.scalar(select(func.coalesce(func.sum(Budget.amount), 0)).where(
        Budget.department_id == department, Budget.month.between(first, last)))
    mine = [Expense.department_id == department, Expense.expense_date.between(first, last)]
    spent = db.scalar(select(func.coalesce(func.sum(Expense.amount), 0)).where(*mine))
    paid = db.scalar(select(func.coalesce(func.sum(Payment.amount), 0))
                     .join(Expense, Expense.id == Payment.expense_id)
                     .where(*mine, Payment.paid_on <= period.end))
    return {"from": first, "to": last, "budget": budget, "spent": spent, "paid": paid,
            "unpaid": spent - paid}
