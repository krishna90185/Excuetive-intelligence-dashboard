"""Importing this package registers every table on Base.metadata."""

from app.db.models import finance, governance, org, publicity, sales

__all__ = ["finance", "governance", "org", "publicity", "sales"]
