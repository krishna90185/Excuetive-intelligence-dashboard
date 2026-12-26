"""Integrity checks that the headline totals agree with their source records."""

import sys

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.finance import Company, Expense, Income, Payment
from app.db.models.sales import Deal, Lead
from app.db.session import get_engine
from app.services import metrics


def run_checks(db: Session) -> list[str]:
    failures: list[str] = []
    company = db.scalars(select(Company)).one()

    rows = db.execute(select(Deal.id, Deal.amount, Income.amount).outerjoin(
        Income, Income.deal_id == Deal.id)).all()
    failures += [f"deal {i}: amount {a} but income {b}" for i, a, b in rows if a != b]

    rows = db.execute(select(Lead.id, Lead.status, Deal.id).outerjoin(
        Deal, Deal.lead_id == Lead.id)).all()
    failures += [f"lead {i}: status {s} does not match its deal"
                 for i, s, d in rows if (s == "won") != (d is not None)]

    rows = db.execute(
        select(Expense.id, Expense.amount, func.sum(Payment.amount))
        .join(Payment, Payment.expense_id == Expense.id)
        .group_by(Expense.id).having(func.sum(Payment.amount) > Expense.amount)).all()
    failures += [f"expense {i}: paid {p} exceeds {a}" for i, a, p in rows]

    for column in (Deal.won_on, Lead.created_on, Expense.expense_date, Income.received_on,
                   Payment.paid_on):
        latest = db.scalar(select(func.max(column)))
        if latest and latest > company.as_of_date:
            failures.append(f"{column.table.name}: dated {latest}, after the as-of date")

    whole = metrics.Period(company.opening_date, company.as_of_date)
    ledger = db.scalar(select(func.coalesce(func.sum(Income.amount), 0))
                       .where(Income.category == "sales_revenue"))
    total = metrics.revenue(db, whole).value
    if total != ledger:
        failures.append(f"revenue {total} differs from the sales income ledger {ledger}")
    return failures


def main() -> None:
    with Session(get_engine()) as db:
        failures = run_checks(db)
    print("\n".join(failures[:50]) if failures else "All reconciliation checks passed")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
