"""Add content_type and collection_report to channel_analyses.

Revision ID: 005
Revises: 004
Create Date: 2026-06-09
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("channel_analyses") as batch_op:
        batch_op.add_column(sa.Column("content_type", sa.String(50), nullable=True, server_default="videos"))
        batch_op.add_column(sa.Column("collection_report", sa.JSON(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("channel_analyses") as batch_op:
        batch_op.drop_column("content_type")
        batch_op.drop_column("collection_report")
