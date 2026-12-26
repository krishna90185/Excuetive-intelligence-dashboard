"""Sudden changes worth the MD's attention, computed from the records."""

from datetime import date

from sqlalchemy.orm import Session

from app.services import finance, metrics, publicity, sales, workforce
from app.services.metrics import Period
from app.services.periods import add_months, month_end

CONVERSION_DROP = 0.6  # a region closing at 60% of its usual rate or less
MIN_CLOSED = 20
SUDDEN_CHANGE = 0.3


def alerts_for(db: Session, as_of: date, allowed: set[str],
               department_id: int | None = None) -> list[dict]:
    """Looks at the last complete month against the six months before it."""
    this_month = as_of.replace(day=1)
    last = add_months(this_month, -1)
    month = Period(last, month_end(last))
    history = Period(add_months(last, -6), month_end(add_months(last, -1)))
    found: list[dict] = []

    def alert(area: str, severity: str, title: str, detail: str) -> None:
        if area in allowed:
            found.append({"area": area, "severity": severity, "title": title, "detail": detail,
                          "month": last.isoformat()})

    if "sales" in allowed:
        now = float(metrics.revenue(db, month).value)
        earlier = float(metrics.revenue(db, history).value) / 6
        if earlier and abs(now - earlier) / earlier >= SUDDEN_CHANGE:
            word = "rose" if now > earlier else "fell"
            alert("sales", "medium", f"Revenue {word} sharply",
                  f"INR {now:,.0f} in {last:%B} against a monthly average of INR {earlier:,.0f}")

    usual = {r["code"]: r for r in sales.conversion_by_region(db, history)}
    for region in sales.conversion_by_region(db, month):
        before = usual.get(region["code"])
        if (region["closed"] >= MIN_CLOSED and before and before["conversion_rate"]
                and float(region["conversion_rate"]) <=
                CONVERSION_DROP * float(before["conversion_rate"])):
            alert("sales", "high", f"Conversions fell in {region['name']}",
                  f"{region['conversion_rate']}% in {last:%B} against "
                  f"{before['conversion_rate']}% over the six months before")
    for flag in finance.unusual_spending(db, month):
        alert("finance", "high", f"Unusual {flag['category']} spending", flag["explanation"])
    if "sales_people" in allowed:
        stalled = sales.stalled(db, as_of)
        if len(stalled) >= 40:
            alert("sales_people", "medium", f"{len(stalled)} leads have stalled",
                  "Open with no follow-up for 14 days or more")
    if "workforce" in allowed:
        for group in workforce.groups(workforce.employees(db, month)):
            if department_id is not None and group["department_id"] != department_id:
                continue
            if (group["workload_ratio"] or 0) >= 1.8:
                alert("workforce", "medium", f"{group['name']} is overloaded",
                      f"{group['open_tasks_per_person']} open tasks per person, "
                      f"{group['workload_ratio']} times the company average")
    for row in publicity.reach_by_region(db, as_of):
        if row["change_percent"] <= -10:
            alert("publicity", "medium", f"Brand reach is falling in {row['region_name']}",
                  f"Down {abs(row['change_percent'])}% over six months, "
                  f"{row['gap']:,} below target")
    return found
