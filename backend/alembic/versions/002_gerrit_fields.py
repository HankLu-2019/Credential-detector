"""add gerrit fields to scans

Revision ID: 002
Revises: 001
Create Date: 2026-04-25
"""
from typing import Sequence, Union
import sqlalchemy as sa
from alembic import op

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("scans", sa.Column("gerrit_change_number", sa.Integer(), nullable=True))
    op.add_column("scans", sa.Column("gerrit_patchset_number", sa.Integer(), nullable=True))
    op.add_column("scans", sa.Column("gerrit_vote_status", sa.String(20), nullable=True))


def downgrade() -> None:
    op.drop_column("scans", "gerrit_vote_status")
    op.drop_column("scans", "gerrit_patchset_number")
    op.drop_column("scans", "gerrit_change_number")
