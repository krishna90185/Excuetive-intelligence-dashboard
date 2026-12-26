from datetime import date, datetime, timedelta, timezone
from decimal import Decimal

import pytest

from app.db.models.finance import Company, Expense, Income, Payment
from app.db.models.sales import Call, Deal, Lead, Region
from app.services import metrics
from app.services.metrics import Period
from tests import factories

IST = timezone(timedelta(hours=5, minutes=30))
NOVEMBER = Period(date(2026, 11, 1), date(2026, 11, 30))


@pytest.fixture
def world(db):
    """One won lead on each boundary day, one lost, one outside the period."""
    person = factories.employee(db)
    region = Region(code="SOUTH", name="South India", country_iso_numeric="356")
    db.add_all([region, Company(name="c", currency="INR", opening_balance=Decimal("1000"),
                                opening_date=date(2026, 1, 1), as_of_date=date(2026, 12, 26))])
    db.flush()
    deals = []
    for closed, status, amount in (
        (date(2026, 11, 1), "won", 100), (date(2026, 11, 30), "won", 200),
        (date(2026, 11, 15), "lost", 0), (date(2026, 12, 1), "won", 400),
    ):
        lead = Lead(region_id=region.id, owner_employee_id=person.id, created_on=date(2026, 10, 1),
                    status=status, closed_on=closed)
        db.add(lead)
        db.flush()
        if status == "won":
            deal = Deal(lead_id=lead.id, employee_id=person.id, won_on=closed,
                        amount=Decimal(amount))
            db.add(deal)
            db.flush()
            db.add(Income(received_on=closed, category="sales_revenue", amount=Decimal(amount),
                          deal_id=deal.id))
            deals.append(deal)
    for moment in (datetime(2026, 11, 30, 23, 45, tzinfo=IST), datetime(2026, 12, 1, 0, 15,
                   tzinfo=IST), datetime(2026, 11, 1, 0, 0, tzinfo=IST)):
        db.add(Call(lead_id=lead.id, employee_id=person.id, called_at=moment,
                    connected=True, duration_seconds=60, outcome="callback", is_cold=False))
    expense = Expense(department_id=person.department_id, category="rent",
                      expense_date=date(2026, 11, 30), amount=Decimal("50"), description="r")
    db.add(expense)
    db.flush()
    db.add(Payment(expense_id=expense.id, paid_on=date(2026, 12, 5), amount=Decimal("50")))
    db.flush()
    return {"person": person, "region": region, "deals": deals, "expense": expense}


def test_revenue_and_its_evidence(db, world):
    result = metrics.revenue(db, NOVEMBER)
    assert result.value == Decimal("300")
    assert result.evidence[0].record_ids == [d.id for d in world["deals"][:2]]


def test_total_spend(db, world):
    assert metrics.total_spend(db, NOVEMBER).value == Decimal("50")


def test_active_employees_at_period_end(db, world):
    assert metrics.active_employees(db, NOVEMBER).value == 1
    world["person"].left_on = date(2026, 11, 30)
    db.flush()
    assert metrics.active_employees(db, NOVEMBER).value == 0


def test_calls_use_kolkata_dates(db, world):
    assert metrics.calls_made(db, NOVEMBER).value == 2


def test_conversion_rate(db, world):
    assert metrics.conversion_rate(db, NOVEMBER).value == Decimal("66.67")


def test_no_closed_leads_gives_no_rate(db, world):
    assert metrics.conversion_rate(db, Period(date(2025, 1, 1), date(2025, 1, 31))).value is None


def test_cash_position(db, world):
    assert metrics.cash_position(db, date(2026, 12, 4)).value == Decimal("1700")
    assert metrics.cash_position(db, date(2026, 12, 5)).value == Decimal("1650")


def test_period_cannot_run_backwards():
    with pytest.raises(ValueError):
        Period(date(2026, 2, 1), date(2026, 1, 1))
