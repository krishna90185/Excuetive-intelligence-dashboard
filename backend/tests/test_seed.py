from datetime import date

from sqlalchemy import func, select

from app.db.models.sales import Lead
from app.db.seed.generate import generate
from app.db.seed.load import load


def test_same_seed_same_data():
    assert generate(20261226) == generate(20261226)


def test_no_future_records():
    d = generate()
    assert max(x["won_on"] for x in d["deals"]) <= date(2026, 12, 26)
    assert max(x["called_at"].date() for x in d["calls"]) <= date(2026, 12, 26)
    assert len(d["employees"]) == 60 and len(d["regions"]) == 7


def test_loading_twice_does_not_duplicate(db, data):
    load(db, data)
    load(db, data)
    assert db.scalar(select(func.count(Lead.id))) == len(data["leads"])
