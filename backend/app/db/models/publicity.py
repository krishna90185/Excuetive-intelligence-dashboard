from datetime import date

from pgvector.sqlalchemy import Vector
from sqlalchemy import ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class PublicityActivity(Base):
    __tablename__ = "publicity_activities"
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id"), index=True)
    expense_id: Mapped[int | None] = mapped_column(ForeignKey("expenses.id"), unique=True)
    name: Mapped[str]
    activity_date: Mapped[date] = mapped_column(index=True)


class BrandReach(Base):
    __tablename__ = "brand_reach"
    __table_args__ = (UniqueConstraint("region_id", "month"),)
    region_id: Mapped[int] = mapped_column(ForeignKey("regions.id"), index=True)
    month: Mapped[date] = mapped_column(index=True)
    reach: Mapped[int]
    target_reach: Mapped[int]


class Document(Base):
    __tablename__ = "documents"
    kind: Mapped[str] = mapped_column(String(30), index=True)
    region_id: Mapped[int | None] = mapped_column(ForeignKey("regions.id"), index=True)
    title: Mapped[str]
    body: Mapped[str] = mapped_column(Text)
    embedding: Mapped[list[float] | None] = mapped_column(Vector)
