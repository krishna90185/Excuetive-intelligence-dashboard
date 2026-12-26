from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Money, one_of

ROLES = (
    "md",
    "finance_manager",
    "sales_manager",
    "marketing_manager",
    "hr_manager",
    "department_manager",
    "analyst",
)


class Department(Base):
    __tablename__ = "departments"
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str]


class Team(Base):
    __tablename__ = "teams"
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), index=True)
    region_id: Mapped[int | None] = mapped_column(ForeignKey("regions.id"), index=True)
    name: Mapped[str]


class Employee(Base):
    __tablename__ = "employees"
    __table_args__ = (CheckConstraint("monthly_cost >= 0", name="cost_not_negative"),)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), index=True)
    team_id: Mapped[int | None] = mapped_column(ForeignKey("teams.id"), index=True)
    code: Mapped[str] = mapped_column(String(10), unique=True)
    name: Mapped[str]
    job_title: Mapped[str]
    hired_on: Mapped[date] = mapped_column(index=True)
    left_on: Mapped[date | None]
    monthly_cost: Mapped[Decimal] = mapped_column(Money)


class User(Base):
    __tablename__ = "users"
    __table_args__ = (one_of("role", *ROLES),)
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str | None]
    role: Mapped[str] = mapped_column(String(30))
    employee_id: Mapped[int | None] = mapped_column(ForeignKey("employees.id"), index=True)
    department_id: Mapped[int | None] = mapped_column(ForeignKey("departments.id"), index=True)
    active: Mapped[bool] = mapped_column(default=True)


class Attendance(Base):
    __tablename__ = "attendance"
    __table_args__ = (
        UniqueConstraint("employee_id", "day"),
        one_of("status", "present", "absent", "leave"),
    )
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    day: Mapped[date] = mapped_column(index=True)
    status: Mapped[str] = mapped_column(String(10))
    hours: Mapped[Decimal]


class Task(Base):
    __tablename__ = "tasks"
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    title: Mapped[str]
    assigned_on: Mapped[date] = mapped_column(index=True)
    due_on: Mapped[date]
    completed_on: Mapped[date | None]
    effort_hours: Mapped[Decimal]


class Target(Base):
    __tablename__ = "targets"
    __table_args__ = (
        UniqueConstraint("employee_id", "month", "metric"),
        one_of("metric", "calls", "wins", "revenue"),
    )
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    month: Mapped[date] = mapped_column(index=True)
    metric: Mapped[str] = mapped_column(String(10))
    value: Mapped[Decimal] = mapped_column(Money)
