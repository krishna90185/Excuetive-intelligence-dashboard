import redis
from fastapi import APIRouter, Response
from sqlalchemy import create_engine, text
from sqlalchemy.pool import NullPool

from app.core.config import get_settings

router = APIRouter(prefix="/health", tags=["health"])


def _database_up(url: str) -> bool:
    try:
        engine = create_engine(url, poolclass=NullPool, connect_args={"connect_timeout": 2})
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:  # readiness reports a boolean; details could leak the connection string
        return False
    return True


def _redis_up(url: str) -> bool:
    try:
        with redis.Redis.from_url(url, socket_connect_timeout=2, socket_timeout=2) as client:
            client.ping()
    except Exception:
        return False
    return True


@router.get("/live")
def live() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def ready(response: Response) -> dict:
    settings = get_settings()
    checks = {
        "database": _database_up(settings.database_url),
        "redis": _redis_up(settings.redis_url),
    }
    ok = all(checks.values())
    response.status_code = 200 if ok else 503
    return {"status": "ok" if ok else "degraded", "checks": checks}
