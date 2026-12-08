"""Add translated hints and explanations to problems.

Revision ID: f3b9d2a6c418
Revises: e1a4c7b9d352
Create Date: 2026-12-08
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql


revision: str = "f3b9d2a6c418"
down_revision: Union[str, Sequence[str], None] = "e1a4c7b9d352"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "problems",
        sa.Column("help_translations", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
    )


def downgrade() -> None:
    op.drop_column("problems", "help_translations")
