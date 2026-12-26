from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.seed.generate import generate
from app.db.seed.history import with_history
from app.db.seed.load import load
from app.db.seed.users import with_users
from app.db.session import get_engine


def main() -> None:
    password = get_settings().seed_password
    if not password:
        print("SEED_PASSWORD is not set: demo accounts will not be able to sign in")
    data = with_history(with_users(generate(), password))
    with Session(get_engine()) as session:
        load(session, data)
    print(", ".join(f"{name}={len(rows)}" for name, rows in data.items()))


if __name__ == "__main__":
    main()
