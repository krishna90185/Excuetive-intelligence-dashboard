from datetime import date, timedelta

from app.services.metrics import Period


def month_end(day: date) -> date:
    return date(day.year + day.month // 12, day.month % 12 + 1, 1) - timedelta(days=1)


def add_months(month: date, count: int) -> date:
    """First day of the month `count` months from `month`."""
    index = month.year * 12 + month.month - 1 + count
    return date(index // 12, index % 12 + 1, 1)


def previous(period: Period) -> Period:
    """The comparison period: the month before for part-months, else the same length before."""
    if period.start.day == 1 and period.start.month == period.end.month \
            and period.start.year == period.end.year:
        start = add_months(period.start, -1)
        if period.end == month_end(period.end):
            return Period(start, month_end(start))
        return Period(start, start.replace(day=min(period.end.day, month_end(start).day)))
    length = period.end - period.start
    return Period(period.start - length - timedelta(days=1), period.start - timedelta(days=1))
