"""Add comment_count to channel_videos; add video_selection to channel_analyses.

Revision ID: 004
Revises: 003
Create Date: 2026-06-09
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    with op.batch_alter_table("channel_videos") as batch_op:
        batch_op.add_column(sa.Column("comment_count", sa.BigInteger(), nullable=True))

    with op.batch_alter_table("channel_analyses") as batch_op:
        batch_op.add_column(sa.Column("analysis_depth", sa.String(50), nullable=True))
        batch_op.add_column(sa.Column("video_selection", sa.String(50), nullable=True))
        batch_op.add_column(sa.Column("max_videos", sa.Integer(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("channel_videos") as batch_op:
        batch_op.drop_column("comment_count")

    with op.batch_alter_table("channel_analyses") as batch_op:
        batch_op.drop_column("analysis_depth")
        batch_op.drop_column("video_selection")
        batch_op.drop_column("max_videos")
