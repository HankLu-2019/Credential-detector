"""add index on scans.repository for distinct query and exact-match filter

Revision ID: 004
Revises: 003
Create Date: 2026-04-25
"""
from typing import Sequence, Union
from alembic import op

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index("ix_scans_repository", "scans", ["repository"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_scans_repository", table_name="scans")
