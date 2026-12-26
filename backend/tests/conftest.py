import os
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, make_url, text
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


@pytest.fixture(scope="session")
def seeded_engine(engine, data):
    """A second test database, loaded once with the synthetic company and demo users."""
    from app.db.seed.history import with_history
    from app.db.seed.load import load
    from app.db.seed.users import with_users

    url = engine.url.set(database="eid_seeded_test")
    with engine.connect().execution_options(isolation_level="AUTOCOMMIT") as connection:
        exists = connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = 'eid_seeded_test'"))
        if not exists:
            connection.execute(text("CREATE DATABASE eid_seeded_test"))
    config = Config(str(BACKEND / "alembic.ini"))
    config.set_main_option(
        "sqlalchemy.url", url.render_as_string(hide_password=False).replace("%", "%%"))
    command.upgrade(config, "head")
    seeded = create_engine(url)
    with Session(seeded) as session:
        load(session, with_history(with_users(data, "test-password-1")))
    yield seeded
    seeded.dispose()


@pytest.fixture
def seeded(seeded_engine):
    with seeded_engine.connect() as connection:
        transaction = connection.begin()
        with Session(connection, join_transaction_mode="create_savepoint") as session:
            yield session
        transaction.rollback()


@pytest.fixture
def client(seeded):
    from fastapi.testclient import TestClient

    from app.db.session import get_session
    from app.main import create_app

    app = create_app()
    app.dependency_overrides[get_session] = lambda: seeded
    return TestClient(app)


@pytest.fixture
def auth(seeded):
    """auth('md') -> headers for that role."""
    from sqlalchemy import select

    from app.db.models.org import User
    from app.security.tokens import create_token

    def headers(role: str) -> dict[str, str]:
        user = seeded.scalars(select(User).where(User.role == role)).first()
        return {"Authorization": f"Bearer {create_token(user.id, 'access')}"}

    return headers
