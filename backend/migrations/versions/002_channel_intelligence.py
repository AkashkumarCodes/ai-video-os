"""Channel Intelligence — create channels, channel_videos, channel_analyses tables.

Revision ID: 002
Revises: 001
Create Date: 2026-06-09

Tables created:
  - channels
  - channel_videos
  - channel_analyses
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── channels ──────────────────────────────────────────────────────────────
    op.create_table(
        "channels",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column("url", sa.String(2048), nullable=False),
        sa.Column("platform", sa.String(50), nullable=False, server_default="youtube"),
        sa.Column("name", sa.String(500), nullable=True),
        sa.Column("handle", sa.String(200), nullable=True),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("status", sa.String(50), nullable=False, server_default="pending"),
        sa.Column("subscriber_count", sa.Integer, nullable=True),
        sa.Column("video_count", sa.Integer, nullable=True),
        sa.Column("metadata", sa.JSON, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint("url", name="uq_channels_url"),
    )
    op.create_index("ix_channels_url", "channels", ["url"], unique=True)
    op.create_index("ix_channels_handle", "channels", ["handle"])
    op.create_index("ix_channels_status", "channels", ["status"])

    # ── channel_videos ────────────────────────────────────────────────────────
    op.create_table(
        "channel_videos",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "channel_id",
            sa.String(36),
            sa.ForeignKey("channels.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("platform_video_id", sa.String(200), nullable=False),
        sa.Column("title", sa.String(1000), nullable=False),
        sa.Column("url", sa.String(2048), nullable=False),
        sa.Column("description", sa.Text, nullable=True),
        sa.Column("duration_seconds", sa.Integer, nullable=True),
        sa.Column("view_count", sa.BigInteger, nullable=True),
        sa.Column("like_count", sa.BigInteger, nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("thumbnail_url", sa.String(2048), nullable=True),
        sa.Column("metadata", sa.JSON, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_channel_videos_channel_id", "channel_videos", ["channel_id"])
    op.create_index("ix_channel_videos_platform_video_id", "channel_videos", ["platform_video_id"])
    op.create_index("ix_channel_videos_published_at", "channel_videos", ["published_at"])

    # ── channel_analyses ──────────────────────────────────────────────────────
    op.create_table(
        "channel_analyses",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "channel_id",
            sa.String(36),
            sa.ForeignKey("channels.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "job_id",
            sa.String(36),
            sa.ForeignKey("jobs.id", ondelete="SET NULL"),
            nullable=True,
        ),
        sa.Column("status", sa.String(50), nullable=False, server_default="pending"),
        sa.Column("summary", sa.Text, nullable=True),
        sa.Column("top_topics", sa.JSON, nullable=True),
        sa.Column("content_patterns", sa.JSON, nullable=True),
        sa.Column("posting_frequency_days", sa.Float, nullable=True),
        sa.Column("avg_view_count", sa.Float, nullable=True),
        sa.Column("total_videos_analyzed", sa.Integer, nullable=False, server_default="0"),
        sa.Column("error_message", sa.Text, nullable=True),
        sa.Column("raw_result", sa.JSON, nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
    )
    op.create_index("ix_channel_analyses_channel_id", "channel_analyses", ["channel_id"])
    op.create_index("ix_channel_analyses_job_id", "channel_analyses", ["job_id"])
    op.create_index("ix_channel_analyses_status", "channel_analyses", ["status"])


def downgrade() -> None:
    op.drop_table("channel_analyses")
    op.drop_table("channel_videos")
    op.drop_table("channels")
