from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.db.models.finance import Expense
from app.db.models.governance import Recommendation
from app.db.models.org import Department


def recommendation(**extra) -> Recommendation:
    return Recommendation(
        category="marketing_budget",
        title="t",
        description="d",
        priority="medium",
        payload={},
        **extra,
    )


def test_expense_cannot_be_negative(db):
    department = Department(code="FIN", name="Finance")
    db.add(department)
    db.flush()
    db.add(
        Expense(
            department_id=department.id,
            category="rent",
            expense_date=date(2026, 1, 1),
            amount=Decimal("-1"),
            description="x",
        )
    )
    with pytest.raises(IntegrityError):
        db.flush()


def test_recommendation_status_is_restricted(db):
    db.add(recommendation(status="done"))
    with pytest.raises(IntegrityError):
        db.flush()


def test_recommendation_starts_pending(db):
    row = recommendation()
    db.add(row)
    db.flush()
    db.refresh(row)
    assert row.status == "pending"
