import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, make_url
from sqlalchemy.orm import Session

from app.core.config import get_settings

BACKEND = Path(__file__).resolve().parents[1]


def _test_url() -> str:
    url = os.environ.get("TEST_DATABASE_URL")
    if not url:
        base = make_url(get_settings().database_url)
        url = base.set(database="eid_test").render_as_string(hide_password=False)
    # the suite downgrades this database to empty, so it must never be a real one
    assert make_url(url).database.endswith("_test"), "tests need a *_test database"
    return url


@pytest.fixture(scope="session")
def engine():
    url = _test_url()
    config = Config(str(BACKEND / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url.replace("%", "%%"))
    command.downgrade(config, "base")
    command.upgrade(config, "head")
    engine = create_engine(url)
    yield engine
    engine.dispose()


@pytest.fixture
def db(engine):
    """A session whose commits are rolled back after the test."""
    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture(scope="session")
def data():
    from app.db.seed.generate import generate

    return generate()
