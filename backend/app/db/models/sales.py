from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Money, one_of


class Region(Base):
    __tablename__ = "regions"
    code: Mapped[str] = mapped_column(String(10), unique=True)
    name: Mapped[str]
    country_iso_numeric: Mapped[str] = mapped_column(String(3))


class Channel(Base):
    __tablename__ = "channels"
    code: Mapped[str] = mapped_column(String(20), unique=True)
    name: Mapped[str]


class Campaign(Base):
    __tablename__ = "campaigns"
    __table_args__ = (CheckConstraint("ends_on >= starts_on", name="dates_ordered"),)
    channel_id: Mapped[int] = mapped_column(ForeignKey("channels.id"), index=True)
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id"), index=True)
    name: Mapped[str]
    starts_on: Mapped[date] = mapped_column(index=True)
    ends_on: Mapped[date]
    budget: Mapped[Decimal] = mapped_column(Money)


class Lead(Base):
    __tablename__ = "leads"
    __table_args__ = (
        one_of("status", "open", "won", "lost"),
        CheckConstraint("(status = 'open') = (closed_on IS NULL)", name="closed_matches_status"),
    )
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id"), index=True)
    campaign_id: Mapped[int | None] = mapped_column(ForeignKey("campaigns.id"), index=True)
    owner_employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    created_on: Mapped[date] = mapped_column(index=True)
    status: Mapped[str] = mapped_column(String(10))
    qualified_on: Mapped[date | None]
    closed_on: Mapped[date | None] = mapped_column(index=True)
    lost_reason: Mapped[str | None]


class Call(Base):
    __tablename__ = "calls"
    lead_id: Mapped[int] = mapped_column(ForeignKey("leads.id"), index=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    called_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    connected: Mapped[bool]
    duration_seconds: Mapped[int]
    outcome: Mapped[str] = mapped_column(String(30))
    is_cold: Mapped[bool]


class FollowUp(Base):
    __tablename__ = "follow_ups"
    lead_id: Mapped[int] = mapped_column(ForeignKey("leads.id"), index=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    due_on: Mapped[date] = mapped_column(index=True)
    done_on: Mapped[date | None]
    note: Mapped[str]


class Deal(Base):
    __tablename__ = "deals"
    __table_args__ = (CheckConstraint("amount > 0", name="amount_positive"),)
    lead_id: Mapped[int] = mapped_column(ForeignKey("leads.id"), unique=True)
    employee_id: Mapped[int] = mapped_column(ForeignKey("employees.id"), index=True)
    won_on: Mapped[date] = mapped_column(index=True)
    amount: Mapped[Decimal] = mapped_column(Money)
