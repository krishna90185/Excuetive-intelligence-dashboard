"""Slow down password guessing: five failures for an email block it for fifteen minutes.

Counted in Redis; if Redis is down, sign-in still works and the count lives in this process.
"""

import time

import redis

from app.core.config import get_settings

LIMIT = 5
WINDOW = 15 * 60
_local: dict[str, list[float]] = {}


def _client() -> redis.Redis:
    return redis.Redis.from_url(get_settings().redis_url, socket_connect_timeout=0.5,
                                socket_timeout=0.5)


def _recent(email: str) -> list[float]:
    _local[email] = [t for t in _local.get(email, []) if t > time.time() - WINDOW]
    return _local[email]


def blocked(email: str) -> bool:
    try:
        return int(_client().get(f"login-failures:{email}") or 0) >= LIMIT
    except redis.RedisError:
        return len(_recent(email)) >= LIMIT


def failed(email: str) -> None:
    try:
        with _client().pipeline() as pipe:
            pipe.incr(f"login-failures:{email}").expire(f"login-failures:{email}", WINDOW)
            pipe.execute()
    except redis.RedisError:
        _recent(email).append(time.time())


def reset(email: str) -> None:
    _local.pop(email, None)
    try:
        _client().delete(f"login-failures:{email}")
    except redis.RedisError:
        pass
