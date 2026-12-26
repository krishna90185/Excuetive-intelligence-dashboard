from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, one_of


def _now_column():
    return mapped_column(DateTime(timezone=True), server_default=func.now())


class AgentRun(Base):
    __tablename__ = "agent_runs"
    __table_args__ = (one_of("status", "running", "succeeded", "failed"),)
    agent: Mapped[str] = mapped_column(String(30), index=True)
    status: Mapped[str] = mapped_column(String(10))
    started_at: Mapped[datetime] = _now_column()
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error: Mapped[str | None] = mapped_column(Text)
    llm_cost: Mapped[Decimal | None]


class Finding(Base):
    __tablename__ = "findings"
    run_id: Mapped[int] = mapped_column(ForeignKey("agent_runs.id"), index=True)
    title: Mapped[str]
    payload: Mapped[dict] = mapped_column(JSONB)


class Recommendation(Base):
    __tablename__ = "recommendations"
    __table_args__ = (
        one_of("status", "pending", "approved", "rejected", "deferred"),
        one_of("priority", "high", "medium", "low"),
        Index("uq_recommendations_key", text("(payload->>'key')"), unique=True),
    )
    run_id: Mapped[int | None] = mapped_column(ForeignKey("agent_runs.id"), index=True)
    category: Mapped[str] = mapped_column(String(30), index=True)
    title: Mapped[str]
    description: Mapped[str] = mapped_column(Text)
    priority: Mapped[str] = mapped_column(String(10))
    payload: Mapped[dict] = mapped_column(JSONB)
    confidence: Mapped[Decimal | None]
    status: Mapped[str] = mapped_column(String(10), server_default="pending", index=True)


class Decision(Base):
    __tablename__ = "decisions"
    __table_args__ = (one_of("decision", "approved", "rejected", "deferred"),)
    recommendation_id: Mapped[int] = mapped_column(ForeignKey("recommendations.id"), index=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    decision: Mapped[str] = mapped_column(String(10))
    note: Mapped[str | None] = mapped_column(Text)
    decided_at: Mapped[datetime] = _now_column()


class AuditEvent(Base):
    __tablename__ = "audit_events"
    user_id: Mapped[int | None] = mapped_column(ForeignKey("users.id"), index=True)
    action: Mapped[str] = mapped_column(String(40), index=True)
    entity: Mapped[str] = mapped_column(String(40))
    entity_id: Mapped[int | None]
    at: Mapped[datetime] = _now_column()
    detail: Mapped[dict] = mapped_column(JSONB, default=dict)
