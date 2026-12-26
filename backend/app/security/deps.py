from collections.abc import Callable

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.db.models.governance import AuditEvent
from app.db.models.org import User
from app.db.session import get_session
from app.security.permissions import areas
from app.security.tokens import read_token

bearer = HTTPBearer(auto_error=False)

# reading these is recorded
AUDITED = {"finance", "sales_people", "workforce", "audit"}


def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_session),
) -> User:
    user_id = read_token(credentials.credentials, "access") if credentials else None
    user = db.get(User, user_id) if user_id else None
    if not user or not user.active:
        raise HTTPException(401, "Sign in required")
    return user


def audit(db: Session, user_id: int | None, action: str, entity: str,
          entity_id: int | None = None, **detail) -> None:
    db.add(AuditEvent(user_id=user_id, action=action, entity=entity, entity_id=entity_id,
                      detail=detail))
    db.commit()


def department_scope(user: User) -> int | None:
    """The one department a department manager is limited to; None means no limit."""
    if user.role != "department_manager":
        return None
    if user.department_id is None:
        raise HTTPException(403, "Your account has no department yet")
    return user.department_id


def require(area: str) -> Callable[..., User]:
    def check(user: User = Depends(current_user), db: Session = Depends(get_session)) -> User:
        if area not in areas(user):
            audit(db, user.id, "access_denied", area)
            raise HTTPException(403, "Your role does not allow this")
        if area in AUDITED:
            audit(db, user.id, "read", area)
        return user

    return check
