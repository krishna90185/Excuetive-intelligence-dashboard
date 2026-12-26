"""Bring a database up to date and, if it is empty, load the synthetic company and run agents."""

from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.agents import orchestrator
from app.core.config import get_settings
from app.db.models.finance import Company
from app.db.seed.generate import generate
from app.db.seed.history import with_history
from app.db.seed.load import load
from app.db.seed.users import with_users
from app.db.session import get_engine
from app.services.llm import get_llm


def bootstrap() -> None:
    command.upgrade(Config(str(Path(__file__).resolve().parents[2] / "alembic.ini")), "head")
    with Session(get_engine()) as db:
        if db.scalars(select(Company)).first():
            return
        password = get_settings().seed_password
        if not password:
            print("SEED_PASSWORD is not set: demo accounts will not be able to sign in")
        load(db, with_history(with_users(generate(), password)))
        orchestrator.run_all(db, get_llm())
        print("Loaded the synthetic company and ran the agents")


if __name__ == "__main__":
    bootstrap()
