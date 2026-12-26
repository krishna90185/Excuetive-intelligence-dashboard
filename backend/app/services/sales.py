"""Sales and calling figures, company → team → employee."""

from datetime import date, timedelta

from sqlalchemy import exists, func, select
from sqlalchemy.orm import Session

from app.db.models.org import Employee, Target, Team
from app.db.models.sales import Call, Deal, FollowUp, Lead, Region
from app.services.metrics import Period, percent

STALLED_AFTER_DAYS = 14


def _lead_filters(region_id: int | None, team_id: int | None) -> list:
    filters = []
    if region_id is not None:
        filters.append(Lead.region_id == region_id)
    if team_id is not None:
        filters.append(Lead.owner_employee_id.in_(
            select(Employee.id).where(Employee.team_id == team_id)))
    return filters


def funnel(db: Session, period: Period, region_id: int | None = None,
           team_id: int | None = None) -> list[dict]:
    """Leads created in the period, and how far that same group has got."""
    base = [Lead.created_on.between(period.start, period.end),
            *_lead_filters(region_id, team_id)]

    def count(*extra) -> int:
        return db.scalar(select(func.count(Lead.id)).where(*base, *extra))

    contacted = exists().where(Call.lead_id == Lead.id, Call.connected.is_(True))
    return [
        {"stage": "Leads", "count": count()},
        {"stage": "Contacted", "count": count(contacted)},
        {"stage": "Qualified", "count": count(Lead.qualified_on.is_not(None))},
        {"stage": "Won", "count": count(Lead.status == "won")},
    ]


def _per_employee(db: Session, period: Period, region_id: int | None) -> dict[int, dict]:
    start, end = period.bounds()
    stats: dict[int, dict] = {}

    def row(employee_id: int) -> dict:
        return stats.setdefault(employee_id, {
            "calls": 0, "contacts": 0, "qualified": 0, "won": 0, "closed": 0, "revenue": 0,
            "follow_ups_missed": 0})

    calls = select(Call.employee_id, func.count(Call.id),
                   func.count(Call.id).filter(Call.connected)).where(
        Call.called_at >= start, Call.called_at < end)
    if region_id is not None:
        calls = calls.join(Lead, Lead.id == Call.lead_id).where(Lead.region_id == region_id)
    for employee_id, total, connected in db.execute(calls.group_by(Call.employee_id)):
        row(employee_id).update(calls=total, contacts=connected)

    in_region = _lead_filters(region_id, None)
    closed = select(Lead.owner_employee_id, func.count(Lead.id),
                    func.count(Lead.id).filter(Lead.status == "won")).where(
        Lead.closed_on.between(period.start, period.end), *in_region)
    for employee_id, total, won in db.execute(closed.group_by(Lead.owner_employee_id)):
        row(employee_id).update(closed=total, won=won)

    qualified = select(Lead.owner_employee_id, func.count(Lead.id)).where(
        Lead.qualified_on.between(period.start, period.end), *in_region)
    for employee_id, total in db.execute(qualified.group_by(Lead.owner_employee_id)):
        row(employee_id)["qualified"] = total

    revenue = select(Deal.employee_id, func.sum(Deal.amount)).where(
        Deal.won_on.between(period.start, period.end))
    if region_id is not None:
        revenue = revenue.join(Lead, Lead.id == Deal.lead_id).where(Lead.region_id == region_id)
    for employee_id, total in db.execute(revenue.group_by(Deal.employee_id)):
        row(employee_id)["revenue"] = total

    missed = select(FollowUp.employee_id, func.count(FollowUp.id)).where(
        FollowUp.due_on.between(period.start, period.end), FollowUp.done_on.is_(None))
    if region_id is not None:
        missed = missed.join(Lead, Lead.id == FollowUp.lead_id).where(Lead.region_id == region_id)
    for employee_id, total in db.execute(missed.group_by(FollowUp.employee_id)):
        row(employee_id)["follow_ups_missed"] = total
    return stats


def employees(db: Session, period: Period, team_id: int | None = None,
              region_id: int | None = None) -> list[dict]:
    query = select(Employee).where(Employee.team_id.is_not(None))
    if team_id is not None:
        query = query.where(Employee.team_id == team_id)
    stats = _per_employee(db, period, region_id)
    targets = dict(db.execute(
        select(Target.employee_id, func.sum(Target.value)).where(
            Target.metric == "wins",
            Target.month.between(period.start.replace(day=1), period.end))
        .group_by(Target.employee_id)).all())
    rows = []
    for person in db.scalars(query.order_by(Employee.id)):
        s = stats.get(person.id)
        if region_id is not None and s is None:
            continue
        s = s or {"calls": 0, "contacts": 0, "qualified": 0, "won": 0, "closed": 0, "revenue": 0,
                  "follow_ups_missed": 0}
        rows.append({
            "employee_id": person.id, "name": person.name, "team_id": person.team_id,
            "job_title": person.job_title, **s,
            "conversion_rate": percent(s["won"], s["closed"]),
            "wins_target": targets.get(person.id),
        })
    return rows


def teams(db: Session, period: Period, region_id: int | None = None) -> list[dict]:
    people = employees(db, period, region_id=region_id)
    result = []
    for team in db.scalars(select(Team).order_by(Team.id)):
        members = [p for p in people if p["team_id"] == team.id]
        if not members:
            continue
        total = {key: sum(p[key] for p in members) for key in
                 ("calls", "contacts", "qualified", "won", "closed", "revenue",
                  "follow_ups_missed")}
        result.append({
            "team_id": team.id, "name": team.name, "people": len(members), **total,
            "calls_per_person": round(total["calls"] / len(members), 1),
            "conversion_rate": percent(total["won"], total["closed"]),
        })
    return result


def stalled(db: Session, as_of: date, region_id: int | None = None,
            team_id: int | None = None) -> list[dict]:
    """Open leads with no follow-up in the last 14 days."""
    since = as_of - timedelta(days=STALLED_AFTER_DAYS - 1)
    touched = exists().where(FollowUp.lead_id == Lead.id, FollowUp.done_on >= since)
    last = (select(func.max(FollowUp.done_on)).where(FollowUp.lead_id == Lead.id)
            .correlate(Lead).scalar_subquery())
    query = (
        select(Lead.id, Lead.created_on, last, Employee.id, Employee.name, Team.name, Region.name)
        .join(Employee, Employee.id == Lead.owner_employee_id)
        .join(Team, Team.id == Employee.team_id)
        .join(Region, Region.id == Lead.region_id)
        .where(Lead.status == "open", Lead.created_on < since, ~touched,
               *_lead_filters(region_id, team_id))
        .order_by(Lead.created_on, Lead.id)
    )
    return [
        {"lead_id": i, "created_on": created, "last_follow_up": done, "employee_id": e,
         "owner": owner, "team": team, "region": region}
        for i, created, done, e, owner, team, region in db.execute(query)
    ]


def loss_reasons(db: Session, period: Period, region_id: int | None = None) -> list[dict]:
    query = select(Lead.lost_reason, func.count(Lead.id)).where(
        Lead.status == "lost", Lead.closed_on.between(period.start, period.end),
        *_lead_filters(region_id, None))
    rows = db.execute(query.group_by(Lead.lost_reason).order_by(func.count(Lead.id).desc()))
    return [{"reason": reason, "count": count} for reason, count in rows]


def conversion_by_region(db: Session, period: Period) -> list[dict]:
    query = (select(Region.id, Region.code, Region.name, func.count(Lead.id),
                    func.count(Lead.id).filter(Lead.status == "won"))
             .join(Lead, Lead.region_id == Region.id)
             .where(Lead.closed_on.between(period.start, period.end))
             .group_by(Region.id).order_by(Region.id))
    return [{"region_id": i, "code": code, "name": name, "closed": closed, "won": won,
             "conversion_rate": percent(won, closed)}
            for i, code, name, closed, won in db.execute(query)]
