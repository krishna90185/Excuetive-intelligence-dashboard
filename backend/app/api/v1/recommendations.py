from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.v1.common import plain
from app.db.models.governance import Decision, Recommendation
from app.db.models.org import User
from app.db.session import get_session
from app.security.deps import audit, current_user
from app.security.permissions import areas, may_decide, may_view
from app.services import outcomes

router = APIRouter(prefix="/recommendations", tags=["recommendations"])

PRIORITY = {"high": 0, "medium": 1, "low": 2}


class DecisionIn(BaseModel):
    decision: Literal["approved", "rejected", "deferred"]
    note: str | None = Field(None, max_length=1000)


def _challenge(payload: dict, user: User) -> dict | None:
    """The verdict is for everyone who sees the proposal; the company's cash is not."""
    full = payload.get("finance_challenge")
    if not full or "finance" in areas(user):
        return full
    return {"affordable": full["affordable"], "rule": full["rule"]}


def _json(db: Session, row: Recommendation, user: User) -> dict:
    payload = row.payload
    history = db.execute(
        select(Decision, User.email).join(User, User.id == Decision.user_id)
        .where(Decision.recommendation_id == row.id).order_by(Decision.id)).all()
    approved = next((d for d, _ in reversed(history) if d.decision == "approved"), None)
    outcome = payload.get("outcome")
    if not outcome and row.status == "approved" and payload.get("track") and approved:
        outcome = outcomes.measured(db, payload["track"], approved.decided_at.date())
    return plain({
        "id": row.id, "category": row.category, "title": row.title,
        "description": row.description, "priority": row.priority, "status": row.status,
        "confidence": row.confidence, "requires_human_approval": True,
        "supporting_metrics": payload.get("metrics", []), "evidence": payload.get("evidence", []),
        "assumptions": payload.get("assumptions", []),
        "limitations": payload.get("limitations", []),
        "expected_impact": payload.get("expected_impact"),
        "monthly_cost": payload.get("monthly_cost"),
        "finance_challenge": _challenge(payload, user),
        "review": {k: payload[k] for k in ("strengths", "gaps", "next_actions") if k in payload}
        or None,
        "outcome": outcome,
        "tracked": bool(payload.get("track") or payload.get("outcome")),
        "can_decide": row.status in ("pending", "deferred")
        and may_decide(user, row.category, payload.get("department_id")),
        "decisions": [{"decision": d.decision, "by": email, "at": d.decided_at, "note": d.note}
                      for d, email in history],
    })


def _visible(user: User, row: Recommendation) -> bool:
    return may_view(user, row.category, row.payload.get("department_id"))


@router.get("")
def list_all(status: str | None = None, category: str | None = None,
             user: User = Depends(current_user), db: Session = Depends(get_session)) -> dict:
    query = select(Recommendation)
    if status:
        query = query.where(Recommendation.status == status)
    if category:
        query = query.where(Recommendation.category == category)
    rows = [r for r in db.scalars(query) if _visible(user, r)]
    rows.sort(key=lambda r: (PRIORITY[r.priority], r.id))
    return {"total": len(rows), "items": [_json(db, r, user) for r in rows]}


@router.post("/{recommendation_id}/decision")
def decide(recommendation_id: int, body: DecisionIn, user: User = Depends(current_user),
           db: Session = Depends(get_session)) -> dict:
    row = db.get(Recommendation, recommendation_id, with_for_update=True)
    if not row or not _visible(user, row):
        raise HTTPException(404, "No such recommendation")
    if not may_decide(user, row.category, row.payload.get("department_id")):
        audit(db, user.id, "access_denied", "recommendation", row.id)
        raise HTTPException(403, "Your role cannot decide this")
    if row.status not in ("pending", "deferred"):
        raise HTTPException(409, f"Already {row.status}")
    row.status = body.decision
    db.add(Decision(recommendation_id=row.id, user_id=user.id, decision=body.decision,
                    note=body.note))
    audit(db, user.id, "decision", "recommendation", row.id, decision=body.decision)
    return _json(db, row, user)
