from collections import Counter
from datetime import date, timedelta
from decimal import Decimal

AS_OF = date(2026, 12, 26)


def ids(data, table, **where):
    return {r["id"] for r in data[table] if all(r[k] == v for k, v in where.items())}


def test_south_conversions_drop_in_november(data):
    south = ids(data, "regions", code="SOUTH")

    def win_rate(start, end):
        closed = [
            x for x in data["leads"]
            if x["region_id"] in south and x["closed_on"] and start <= x["closed_on"] <= end
        ]
        return sum(x["status"] == "won" for x in closed) / len(closed)

    usual = win_rate(date(2026, 1, 1), date(2026, 10, 31))
    assert win_rate(date(2026, 11, 1), date(2026, 11, 30)) <= 0.6 * usual


def test_events_overspend_in_november(data):
    monthly = Counter()
    for x in data["expenses"]:
        if x["category"] == "events" and x["expense_date"].year == 2026:
            monthly[x["expense_date"].month] += x["amount"]
    assert monthly[11] >= Decimal("2.5") * sum(monthly[m] for m in range(5, 11)) / 6


def test_stalled_leads_sit_mostly_in_the_east_team(data):
    since = AS_OF - timedelta(days=13)
    touched = {f["lead_id"] for f in data["follow_ups"] if f["done_on"] and f["done_on"] >= since}
    stalled = [
        x for x in data["leads"]
        if x["status"] == "open" and x["created_on"] < since and x["id"] not in touched
    ]
    east = ids(data, "teams", name="East Sales")
    east_people = {e["id"] for e in data["employees"] if e["team_id"] in east}
    assert len(stalled) >= 40
    assert sum(x["owner_employee_id"] in east_people for x in stalled) > len(stalled) / 2


def test_west_team_is_overloaded(data):
    open_tasks = Counter(t["employee_id"] for t in data["tasks"] if not t["completed_on"])
    west = ids(data, "teams", name="West Sales")
    west_people = [e["id"] for e in data["employees"] if e["team_id"] in west]
    west_mean = sum(open_tasks[i] for i in west_people) / len(west_people)
    assert west_mean >= 1.8 * sum(open_tasks.values()) / len(data["employees"])


def test_calls_do_not_pile_up_in_the_current_month(data):
    def calls(month):
        return sum(1 for c in data["calls"]
                   if (c["called_at"].year, c["called_at"].month) == (2026, month)
                   and c["called_at"].day <= AS_OF.day)

    assert 0.8 <= calls(12) / calls(11) <= 1.2
