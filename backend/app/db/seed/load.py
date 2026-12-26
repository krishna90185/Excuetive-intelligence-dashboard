from sqlalchemy import insert, text
from sqlalchemy.orm import Session

from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.seed.generate import Dataset
from app.services.documents import embed


def load(session: Session, data: Dataset) -> None:
    """Replace everything in the database with this dataset, in one transaction."""
    tables = Base.metadata.sorted_tables
    names = ", ".join(t.name for t in tables)
    session.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
    for table in tables:
        rows = data.get(table.name)
        if not rows:
            continue
        if table.name == "documents":
            rows = [{**r, "embedding": embed(f"{r['title']} {r['body']}")} for r in rows]
        session.execute(insert(table), rows)
        # ids were supplied, so move the sequence past them
        session.execute(text(
            f"SELECT setval(pg_get_serial_sequence('{table.name}', 'id'), "
            f"(SELECT max(id) FROM {table.name}))"
        ))
    session.commit()
