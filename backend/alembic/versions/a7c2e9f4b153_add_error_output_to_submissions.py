"""Keep the runtime error message of a submission.

Revision ID: a7c2e9f4b153
Revises: f3b9d2a6c418
Create Date: 2026-12-09
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "a7c2e9f4b153"
down_revision: Union[str, Sequence[str], None] = "f3b9d2a6c418"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("submissions", sa.Column("error_output", sa.Text(), nullable=True))
    op.add_column(
        "submissions",
        sa.Column("error_test_hidden", sa.Boolean(), nullable=False, server_default="false"),
    )


def downgrade() -> None:
    op.drop_column("submissions", "error_test_hidden")
    op.drop_column("submissions", "error_output")
