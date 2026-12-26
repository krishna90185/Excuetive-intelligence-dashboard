from sqlalchemy.orm import Session

from app.db.seed.generate import generate
from app.db.seed.load import load
from app.db.session import get_engine


def main() -> None:
    data = generate()
    with Session(get_engine()) as session:
        load(session, data)
    print(", ".join(f"{name}={len(rows)}" for name, rows in data.items()))


if __name__ == "__main__":
    main()
