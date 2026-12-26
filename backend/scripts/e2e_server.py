"""A throwaway backend for browser tests: recreates the eid_e2e database, then serves it."""

import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from sqlalchemy import create_engine, make_url, text  # noqa: E402

from app.core.config import get_settings  # noqa: E402

base = make_url(get_settings().database_url)
server = create_engine(base, isolation_level="AUTOCOMMIT")
with server.connect() as connection:
    connection.execute(text("DROP DATABASE IF EXISTS eid_e2e WITH (FORCE)"))
    connection.execute(text("CREATE DATABASE eid_e2e"))
server.dispose()

os.environ.update(
    DATABASE_URL=base.set(database="eid_e2e").render_as_string(hide_password=False),
    SEED_PASSWORD="e2e-password-1",  # exists only in this throwaway database
    CORS_ORIGINS="http://localhost:3100",
    GEMINI_API_KEY="",
)
get_settings.cache_clear()

import uvicorn  # noqa: E402

from app.db.bootstrap import bootstrap  # noqa: E402

bootstrap()
uvicorn.run("app.main:app", port=8100, log_level="warning")
