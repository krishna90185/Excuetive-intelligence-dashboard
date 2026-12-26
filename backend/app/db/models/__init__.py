"""Importing this package registers every table on Base.metadata."""

from app.db.models import org

__all__ = ["org"]
