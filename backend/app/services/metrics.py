"""The only definition of each headline number."""

from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.db.models.finance import Company, Expense, Income, Payment
from app.db.models.org import Employee
from app.db.models.sales import Call, Deal, Lead

IST = timezone(timedelta(hours=5, minutes=30))


@dataclass(frozen=True)
class Period:
    start: date
    end: date

    def __post_init__(self) -> None:
        if self.start > self.end:
            raise ValueError("The period start is after its end")

    def bounds(self) -> tuple[datetime, datetime]:
        """Half-open timestamp range covering the Kolkata calendar days."""
        return (datetime.combine(self.start, time.min, IST),
                datetime.combine(self.end + timedelta(days=1), time.min, IST))


@dataclass
class Evidence:
    source: str
    record_ids: list[int]


@dataclass
class MetricResult:
    value: Decimal | None
    unit: str
    period: Period
    filters: dict[str, int]
    definition: str
    evidence: list[Evidence] = field(default_factory=list)


def percent(part: int, whole: int) -> Decimal | None:
    if not whole:
        return None
    return (Decimal(part) * 100 / whole).quantize(Decimal("0.01"), ROUND_HALF_UP)


def _filters(**values: int | None) -> dict[str, int]:
    return {k: v for k, v in values.items() if v is not None}


def revenue(db: Session, period: Period, region_id: int | None = None) -> MetricResult:
    query = select(Deal.id, Deal.amount).where(Deal.won_on.between(period.start, period.end))
    if region_id is not None:
        query = query.join(Lead, Lead.id == Deal.lead_id).where(Lead.region_id == region_id)
    rows = db.execute(query.order_by(Deal.id)).all()
    return MetricResult(
        sum((r.amount for r in rows), Decimal(0)), "INR", period, _filters(region_id=region_id),
        "Sum of deal amounts won in the period", [Evidence("deals", [r.id for r in rows])])


def total_spend(db: Session, period: Period, department_id: int | None = None) -> MetricResult:
    query = select(Expense.id, Expense.amount).where(
        Expense.expense_date.between(period.start, period.end))
    if department_id is not None:
        query = query.where(Expense.department_id == department_id)
    rows = db.execute(query.order_by(Expense.id)).all()
    return MetricResult(
        sum((r.amount for r in rows), Decimal(0)), "INR", period,
        _filters(department_id=department_id), "Sum of expenses dated in the period",
        [Evidence("expenses", [r.id for r in rows])])


def active_employees(db: Session, period: Period, department_id: int | None = None) -> MetricResult:
    query = select(Employee.id).where(
        Employee.hired_on <= period.end,
        or_(Employee.left_on.is_(None), Employee.left_on > period.end))
    if department_id is not None:
        query = query.where(Employee.department_id == department_id)
    ids = list(db.scalars(query.order_by(Employee.id)))
    return MetricResult(
        Decimal(len(ids)), "employees", period, _filters(department_id=department_id),
        "Employees hired on or before the period end who had not left",
        [Evidence("employees", ids)])


def calls_made(db: Session, period: Period, team_id: int | None = None,
               region_id: int | None = None) -> MetricResult:
    start, end = period.bounds()
    query = select(Call.id).where(Call.called_at >= start, Call.called_at < end)
    if team_id is not None:
        query = query.join(Employee, Employee.id == Call.employee_id).where(
            Employee.team_id == team_id)
    if region_id is not None:
        query = query.join(Lead, Lead.id == Call.lead_id).where(Lead.region_id == region_id)
    ids = list(db.scalars(query.order_by(Call.id)))
    return MetricResult(
        Decimal(len(ids)), "calls", period, _filters(team_id=team_id, region_id=region_id),
        "Calls placed on Kolkata calendar days in the period", [Evidence("calls", ids)])


def conversion_rate(db: Session, period: Period, region_id: int | None = None) -> MetricResult:
    query = select(Lead.id, Lead.status).where(Lead.closed_on.between(period.start, period.end))
    if region_id is not None:
        query = query.where(Lead.region_id == region_id)
    rows = db.execute(query.order_by(Lead.id)).all()
    won = sum(r.status == "won" for r in rows)
    return MetricResult(
        percent(won, len(rows)), "percent", period, _filters(region_id=region_id),
        "Leads won as a share of leads closed (won or lost) in the period",
        [Evidence("leads", [r.id for r in rows])])


def cash_position(db: Session, as_of: date) -> MetricResult:
    company = db.scalars(select(Company)).one()
    received = db.scalar(select(func.coalesce(func.sum(Income.amount), 0))
                         .where(Income.received_on <= as_of))
    paid = db.scalar(select(func.coalesce(func.sum(Payment.amount), 0))
                     .where(Payment.paid_on <= as_of))
    return MetricResult(
        company.opening_balance + received - paid, "INR",
        Period(company.opening_date, as_of), {},
        "Opening balance plus income received minus payments made",
        [Evidence("company", [company.id])])
