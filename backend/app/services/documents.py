"""pgvector search over research notes and policies.

The vectors are hashed word counts, computed locally: they match wording, not meaning, and need no
API key or network.
"""

import hashlib
import math
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models.publicity import Document

DIMENSIONS = 256
STOPWORDS = {"the", "a", "an", "is", "are", "of", "and", "or", "to", "in", "what", "about", "for",
             "our", "do", "we", "how", "by", "on", "be", "it"}


def embed(text: str) -> list[float]:
    vector = [0.0] * DIMENSIONS
    for word in re.findall(r"[a-z]+", text.lower()):
        if word in STOPWORDS:
            continue
        stem = re.sub(r"(ing|ed|s)$", "", word) if len(word) > 4 else word
        vector[int(hashlib.sha1(stem.encode()).hexdigest(), 16) % DIMENSIONS] += 1.0
    length = math.sqrt(sum(v * v for v in vector)) or 1.0
    return [v / length for v in vector]


def search(db: Session, query: str, kind: str | None = None, region_id: int | None = None,
           limit: int = 3) -> list[Document]:
    statement = select(Document).where(Document.embedding.is_not(None))
    if kind:
        statement = statement.where(Document.kind == kind)
    if region_id is not None:
        statement = statement.where(Document.region_id == region_id)
    return list(db.scalars(statement.order_by(
        Document.embedding.cosine_distance(embed(query))).limit(limit)))
