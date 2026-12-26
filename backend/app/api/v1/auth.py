from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.org import User
from app.db.session import get_session
from app.security import throttle
from app.security.deps import audit, current_user
from app.security.passwords import hash_password, verify_password
from app.security.permissions import areas
from app.security.tokens import create_token, read_token

router = APIRouter(prefix="/auth", tags=["auth"])

# verified when the user does not exist, so both failures take as long
_DUMMY = hash_password("not-a-real-password")


class Login(BaseModel):
    email: str
    password: str


class Refresh(BaseModel):
    refresh_token: str


class Tokens(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


def _tokens(user_id: int) -> Tokens:
    return Tokens(access_token=create_token(user_id, "access"),
                  refresh_token=create_token(user_id, "refresh"))


@router.post("/login")
def login(body: Login, db: Session = Depends(get_session)) -> Tokens:
    email = body.email.strip().lower()
    if throttle.blocked(email):
        raise HTTPException(429, "Too many failed attempts. Try again in 15 minutes.")
    user = db.scalars(select(User).where(User.email == email)).first()
    hashed = user.password_hash if user and user.password_hash else _DUMMY
    valid = verify_password(body.password, hashed)
    if not (valid and user and user.active and user.password_hash):
        throttle.failed(email)
        audit(db, user.id if user else None, "login_failed", "auth")
        raise HTTPException(401, "Wrong email or password")
    throttle.reset(email)
    audit(db, user.id, "login", "auth")
    return _tokens(user.id)


@router.post("/refresh")
def refresh(body: Refresh, db: Session = Depends(get_session)) -> Tokens:
    user_id = read_token(body.refresh_token, "refresh")
    user = db.get(User, user_id) if user_id else None
    if not user or not user.active:
        raise HTTPException(401, "Sign in again")
    return _tokens(user.id)


@router.get("/me")
def me(user: User = Depends(current_user)) -> dict:
    return {"id": user.id, "email": user.email, "role": user.role,
            "department_id": user.department_id, "areas": sorted(areas(user))}
