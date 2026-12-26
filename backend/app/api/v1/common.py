from dataclasses import asdict
from datetime import date, datetime
from decimal import Decimal

from fastapi import Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.finance import Company
from app.db.session import get_session
from app.services.metrics import MetricResult, Period

EVIDENCE_CAP = 100


def as_of(db: Session) -> date:
    company = db.scalars(select(Company)).first()
    if not company:
        raise HTTPException(503, "No data loaded yet. Run the seed command.")
    return company.as_of_date


def period_params(
    from_: date | None = Query(None, alias="from"),
    to: date | None = None,
    db: Session = Depends(get_session),
) -> Period:
    """Defaults to the month of the data's as-of date, up to that date.

    A period that only partly overlaps the records is cut to them.
    """
    today = as_of(db)
    opened = db.scalars(select(Company.opening_date)).one()
    end = to or today
    start = from_ or end.replace(day=1)
    if start > end:
        raise HTTPException(422, "The period start is after its end")
    if end < opened or start > today:
        raise HTTPException(422, f"No data for that period. Records run from {opened} to {today}.")
    return Period(max(start, opened), min(end, today))


def plain(value):
    """Make service results JSON-friendly: numbers stay numbers."""
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, dict):
        return {k: plain(v) for k, v in value.items()}
    if isinstance(value, list | tuple):
        return [plain(v) for v in value]
    return value


def period_json(period: Period) -> dict:
    return {"from": period.start.isoformat(), "to": period.end.isoformat()}


def metric_json(result: MetricResult) -> dict:
    body = asdict(result)
    body["period"] = period_json(result.period)
    body["evidence"] = [
        {"source": e.source, "record_count": len(e.record_ids),
         "record_ids": e.record_ids[:EVIDENCE_CAP]}
        for e in result.evidence
    ]
    body["generated_at"] = datetime.now().astimezone().isoformat()
    return plain(body)
