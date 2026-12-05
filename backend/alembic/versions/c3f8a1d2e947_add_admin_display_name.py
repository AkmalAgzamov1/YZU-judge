"""Add the name an admin shows on messages to students.

Revision ID: c3f8a1d2e947
Revises: a1d6e9c3b582
Create Date: 2026-12-05
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "c3f8a1d2e947"
down_revision: Union[str, Sequence[str], None] = "a1d6e9c3b582"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("users", sa.Column("display_name", sa.String(length=40), nullable=True))


def downgrade() -> None:
    op.drop_column("users", "display_name")
