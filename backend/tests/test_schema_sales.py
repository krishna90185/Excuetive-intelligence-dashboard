from datetime import date
from decimal import Decimal

import pytest
from sqlalchemy.exc import IntegrityError

from app.db.models.sales import Deal, Lead, Region
from tests import factories


def make_lead(db, status: str, closed_on: date | None):
    owner = factories.employee(db)
    region = Region(code="SOUTH", name="South India", country_iso_numeric="356")
    db.add(region)
    db.flush()
    lead = Lead(
        region_id=region.id,
        owner_employee_id=owner.id,
        created_on=date(2026, 1, 1),
        status=status,
        closed_on=closed_on,
    )
    db.add(lead)
    db.flush()
    return owner, lead


def test_won_lead_needs_a_closing_date(db):
    with pytest.raises(IntegrityError):
        make_lead(db, "won", None)


def test_open_lead_cannot_have_a_closing_date(db):
    with pytest.raises(IntegrityError):
        make_lead(db, "open", date(2026, 2, 1))


def test_one_deal_per_lead(db):
    owner, lead = make_lead(db, "won", date(2026, 2, 1))
    for _ in range(2):
        db.add(
            Deal(
                lead_id=lead.id,
                employee_id=owner.id,
                won_on=date(2026, 2, 1),
                amount=Decimal("1000"),
            )
        )
    with pytest.raises(IntegrityError):
        db.flush()
