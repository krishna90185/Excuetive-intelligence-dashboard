"""What happened after an approval: the measure a proposal predicted, before and after.

"Before" is the last complete month before the decision, "actual" the first complete month after
it. Nothing is returned until the records cover that month.
"""

from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.finance import Company
from app.db.models.publicity import BrandReach
from app.db.models.sales import Region
from app.services import metrics
from app.services.periods import add_months, month_end

NAMES = {"conversion_rate": "Conversion rate %", "reach": "Brand reach"}


def _value(db: Session, measure: str, region_id: int, month: date) -> float | None:
    if measure == "reach":
        found = db.scalar(select(BrandReach.reach).where(
            BrandReach.region_id == region_id, BrandReach.month == month))
        return float(found) if found is not None else None
    result = metrics.conversion_rate(db, metrics.Period(month, month_end(month)), region_id).value
    return float(result) if result is not None else None


def measured(db: Session, track: dict, decided: date) -> dict | None:
    before, after = add_months(decided, -1), add_months(decided, 1)
    if db.scalar(select(Company.as_of_date)) < month_end(after):
        return None
    region_id = db.scalar(select(Region.id).where(Region.code == track["region"]))
    baseline = _value(db, track["measure"], region_id, before)
    actual = _value(db, track["measure"], region_id, after)
    if baseline is None or actual is None:
        return None
    return {"metric": f"{NAMES[track['measure']]} in {after:%B %Y}", "baseline": baseline,
            "predicted": track["predicted"], "actual": actual}
