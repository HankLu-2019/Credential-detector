"""add created_at index on scans for history page performance

Revision ID: 003
Revises: 002
Create Date: 2026-04-25
"""
from typing import Sequence, Union
from alembic import op

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index("ix_scans_created_at", "scans", ["created_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_scans_created_at", table_name="scans")
