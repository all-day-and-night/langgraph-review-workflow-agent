"""Split creatives.data JSONB into typed columns.

Revision ID: b2c3d4e5fa7b
Revises: a1b2c3d4e5fa
Create Date: 2026-04-13

"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "b2c3d4e5fa7b"
down_revision: str | None = "a1b2c3d4e5fa"
branch_labels: str | list[str] | None = None
depends_on: str | list[str] | None = None


def upgrade() -> None:
    op.add_column("creatives", sa.Column("source_created_at", sa.Date(), nullable=True))
    op.add_column("creatives", sa.Column("channel", sa.String(length=128), nullable=True))
    op.add_column("creatives", sa.Column("product", sa.String(length=255), nullable=True))
    op.add_column("creatives", sa.Column("title", sa.Text(), nullable=True))
    op.add_column("creatives", sa.Column("body_text", sa.Text(), nullable=True))
    op.add_column("creatives", sa.Column("disclaimer_text", sa.Text(), nullable=True))
    op.add_column("creatives", sa.Column("target", sa.String(length=128), nullable=True))
    op.add_column(
        "creatives",
        sa.Column("tags", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )

    op.execute(
        """
        UPDATE creatives SET
          source_created_at = CASE
            WHEN NULLIF(trim(data->>'created_at'), '') IS NOT NULL
            THEN (NULLIF(trim(data->>'created_at'), ''))::date
            ELSE NULL
          END,
          channel = data->>'channel',
          product = data->>'product',
          title = data->>'title',
          body_text = data->>'body_text',
          disclaimer_text = COALESCE(data->>'disclaimer_text', ''),
          target = data->>'target',
          tags = COALESCE(data->'tags', '[]'::jsonb)
        WHERE data IS NOT NULL
        """
    )

    op.drop_column("creatives", "data")


def downgrade() -> None:
    op.add_column(
        "creatives",
        sa.Column("data", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.execute(
        """
        UPDATE creatives SET data = jsonb_strip_nulls(jsonb_build_object(
          'creative_id', creative_id,
          'created_at', CASE WHEN source_created_at IS NOT NULL
            THEN to_char(source_created_at, 'YYYY-MM-DD') END,
          'channel', channel,
          'product', product,
          'title', title,
          'body_text', body_text,
          'disclaimer_text', COALESCE(disclaimer_text, ''),
          'target', target,
          'tags', COALESCE(tags, '[]'::jsonb)
        ))
        """
    )
    op.drop_column("creatives", "tags")
    op.drop_column("creatives", "target")
    op.drop_column("creatives", "disclaimer_text")
    op.drop_column("creatives", "body_text")
    op.drop_column("creatives", "title")
    op.drop_column("creatives", "product")
    op.drop_column("creatives", "channel")
    op.drop_column("creatives", "source_created_at")
