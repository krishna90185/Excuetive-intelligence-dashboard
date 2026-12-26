import sys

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


def ensure_safe(session: Session, reset: bool) -> None:
    """Seeding replaces everything, decisions and audit log included, so ask for it by name."""
    if not reset and session.scalars(select(Company)).first():
        raise SystemExit("This database already holds data. Seeding would erase all of it, "
                         "including decisions and the audit log. Add --reset to do that.")


def main() -> None:
    password = get_settings().seed_password
    if not password:
        print("SEED_PASSWORD is not set: demo accounts will not be able to sign in")
    data = with_history(with_users(generate(), password))
    with Session(get_engine()) as session:
        ensure_safe(session, "--reset" in sys.argv[1:])
        load(session, data)
        orchestrator.run_all(session, get_llm())
    print(", ".join(f"{name}={len(rows)}" for name, rows in data.items()))


if __name__ == "__main__":
    main()
