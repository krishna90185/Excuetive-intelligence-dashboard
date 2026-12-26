import secrets
from datetime import UTC, datetime, timedelta
from functools import lru_cache

import jwt

from app.core.config import get_settings

LIFETIME = {"access": timedelta(minutes=30), "refresh": timedelta(days=7)}


@lru_cache
def _secret() -> str:
    # without a configured secret, tokens stop working when the process restarts
    return get_settings().jwt_secret or secrets.token_hex(32)


def create_token(user_id: int, kind: str) -> str:
    claims = {"sub": str(user_id), "type": kind, "exp": datetime.now(UTC) + LIFETIME[kind]}
    return jwt.encode(claims, _secret(), algorithm="HS256")


def read_token(token: str, kind: str) -> int | None:
    try:
        claims = jwt.decode(token, _secret(), algorithms=["HS256"])
    except jwt.InvalidTokenError:
        return None
    return int(claims["sub"]) if claims.get("type") == kind else None
