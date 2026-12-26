from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, Money


class Company(Base):
    __tablename__ = "company"
    name: Mapped[str]
    currency: Mapped[str] = mapped_column(String(3))
    opening_balance: Mapped[Decimal] = mapped_column(Money)
    opening_date: Mapped[date]
    as_of_date: Mapped[date]


class Budget(Base):
    __tablename__ = "budgets"
    __table_args__ = (
        UniqueConstraint("department_id", "category", "month"),
        CheckConstraint("amount >= 0", name="amount_not_negative"),
    )
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), index=True)
    category: Mapped[str] = mapped_column(String(30))
    month: Mapped[date] = mapped_column(index=True)
    amount: Mapped[Decimal] = mapped_column(Money)


class Expense(Base):
    __tablename__ = "expenses"
    __table_args__ = (CheckConstraint("amount >= 0", name="amount_not_negative"),)
    department_id: Mapped[int] = mapped_column(ForeignKey("departments.id"), index=True)
    category: Mapped[str] = mapped_column(String(30), index=True)
    expense_date: Mapped[date] = mapped_column(index=True)
    amount: Mapped[Decimal] = mapped_column(Money)
    description: Mapped[str]


class Payment(Base):
    __tablename__ = "payments"
    __table_args__ = (CheckConstraint("amount > 0", name="amount_positive"),)
    expense_id: Mapped[int] = mapped_column(ForeignKey("expenses.id"), index=True)
    paid_on: Mapped[date] = mapped_column(index=True)
    amount: Mapped[Decimal] = mapped_column(Money)


class Income(Base):
    __tablename__ = "income"
    __table_args__ = (CheckConstraint("amount >= 0", name="amount_not_negative"),)
    received_on: Mapped[date] = mapped_column(index=True)
    category: Mapped[str] = mapped_column(String(30))
    amount: Mapped[Decimal] = mapped_column(Money)
    deal_id: Mapped[int | None] = mapped_column(ForeignKey("deals.id"), unique=True)


class MarketingSpend(Base):
    __tablename__ = "marketing_spend"
    campaign_id: Mapped[int] = mapped_column(ForeignKey("campaigns.id"), index=True)
    expense_id: Mapped[int] = mapped_column(ForeignKey("expenses.id"), unique=True)
