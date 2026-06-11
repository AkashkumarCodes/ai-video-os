"""Video Intelligence Foundation — create video_transcripts, video_scenes, video_events tables.

Revision ID: 003
Revises: 002
Create Date: 2026-06-09

Tables created:
  - video_transcripts
  - video_scenes
  - video_events
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── video_transcripts ──────────────────────────────────────────────────────
    op.create_table(
        "video_transcripts",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "video_id",
            sa.String(36),
            sa.ForeignKey("channel_videos.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("start_time", sa.Float, nullable=False),
        sa.Column("end_time", sa.Float, nullable=False),
        sa.Column("text", sa.Text, nullable=False),
        sa.Column("confidence", sa.Float, nullable=True),
        sa.Column("speaker", sa.String(200), nullable=True),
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
    op.create_index("ix_video_transcripts_video_id", "video_transcripts", ["video_id"])
    op.create_index("ix_video_transcripts_start_time", "video_transcripts", ["start_time"])

    # ── video_scenes ───────────────────────────────────────────────────────────
    op.create_table(
        "video_scenes",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "video_id",
            sa.String(36),
            sa.ForeignKey("channel_videos.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("scene_index", sa.Integer, nullable=False),
        sa.Column("start_time", sa.Float, nullable=False),
        sa.Column("end_time", sa.Float, nullable=False),
        sa.Column("scene_type", sa.String(100), nullable=True),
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
    op.create_index("ix_video_scenes_video_id", "video_scenes", ["video_id"])
    op.create_index("ix_video_scenes_scene_index", "video_scenes", ["scene_index"])

    # ── video_events ───────────────────────────────────────────────────────────
    op.create_table(
        "video_events",
        sa.Column("id", sa.String(36), primary_key=True, nullable=False),
        sa.Column(
            "video_id",
            sa.String(36),
            sa.ForeignKey("channel_videos.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("timestamp", sa.Float, nullable=False),
        sa.Column("event_type", sa.String(100), nullable=False),
        sa.Column("confidence", sa.Float, nullable=True),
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
    op.create_index("ix_video_events_video_id", "video_events", ["video_id"])
    op.create_index("ix_video_events_event_type", "video_events", ["event_type"])
    op.create_index("ix_video_events_timestamp", "video_events", ["timestamp"])


def downgrade() -> None:
    op.drop_table("video_events")
    op.drop_table("video_scenes")
    op.drop_table("video_transcripts")
