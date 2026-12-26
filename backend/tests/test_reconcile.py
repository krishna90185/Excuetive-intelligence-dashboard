from decimal import Decimal

from sqlalchemy import select

from app.db.models.finance import Payment
from app.db.models.sales import Deal
from app.db.seed.load import load
from app.services.reconcile import run_checks


def test_seeded_data_reconciles(db, data):
    load(db, data)
    assert run_checks(db) == []


def test_changed_deal_amount_is_reported(db, data):
    load(db, data)
    deal = db.scalars(select(Deal).limit(1)).one()
    deal.amount += Decimal("1")
    db.flush()
    failures = run_checks(db)
    assert any(f"deal {deal.id}" in f for f in failures)


def test_overpaid_expense_is_reported(db, data):
    load(db, data)
    payment = db.scalars(select(Payment).limit(1)).one()
    payment.amount += Decimal("1")
    db.flush()
    assert any(f"expense {payment.expense_id}" in f for f in run_checks(db))
