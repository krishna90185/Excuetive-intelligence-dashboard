from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.v1.common import plain
from app.db.models.governance import AuditEvent
from app.db.models.org import User
from app.db.session import get_session
from app.security.deps import require

router = APIRouter(prefix="/audit", tags=["audit"])


@router.get("")
def events(limit: int = Query(50, ge=1, le=200), offset: int = Query(0, ge=0),
           action: str | None = None, user: User = Depends(require("audit")),
           db: Session = Depends(get_session)) -> dict:
    where = [AuditEvent.action == action] if action else []
    total = db.scalar(select(func.count(AuditEvent.id)).where(*where))
    rows = db.execute(
        select(AuditEvent, User.email).outerjoin(User, User.id == AuditEvent.user_id)
        .where(*where).order_by(AuditEvent.id.desc()).limit(limit).offset(offset))
    return plain({"total": total, "limit": limit, "offset": offset, "items": [
        {"id": e.id, "at": e.at, "user": email, "action": e.action, "entity": e.entity,
         "entity_id": e.entity_id, "detail": e.detail} for e, email in rows]})
