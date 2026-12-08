"""Add translated statements to problems.

Revision ID: e1a4c7b9d352
Revises: c3f8a1d2e947
Create Date: 2026-12-08
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = "e1a4c7b9d352"
down_revision: Union[str, Sequence[str], None] = "c3f8a1d2e947"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "problems",
        sa.Column("statement_translations", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
    )


def downgrade() -> None:
    op.drop_column("problems", "statement_translations")
