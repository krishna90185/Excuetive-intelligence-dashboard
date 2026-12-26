"""one recommendation per key

Revision ID: 0003
Revises: 0002
"""

import sqlalchemy as sa

from alembic import op

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index("uq_recommendations_key", "recommendations",
                    [sa.text("(payload->>'key')")], unique=True)


def downgrade() -> None:
    op.drop_index("uq_recommendations_key", table_name="recommendations")
