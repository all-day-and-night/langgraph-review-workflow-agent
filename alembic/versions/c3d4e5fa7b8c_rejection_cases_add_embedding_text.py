"""rejection_cases: add embedding_text column

Revision ID: c3d4e5fa7b8c
Revises: b2c3d4e5fa7b
Create Date: 2026-04-13

"""
from __future__ import annotations

import sqlalchemy as sa

from alembic import op

revision = "c3d4e5fa7b8c"
down_revision = "b2c3d4e5fa7b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "rejection_cases",
        sa.Column("embedding_text", sa.Text(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("rejection_cases", "embedding_text")
