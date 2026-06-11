"""ChannelVideo ORM model — one video entry from a channel."""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import TimestampedBase


class ChannelVideo(TimestampedBase):
    """An individual video record scraped from a channel."""

    __tablename__ = "channel_videos"

    channel_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("channels.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="Parent channel UUID.",
    )
    platform_video_id: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        index=True,
        doc="Platform-native video identifier (e.g. YouTube video ID).",
    )
    title: Mapped[str] = mapped_column(
        String(1000),
        nullable=False,
        doc="Video title.",
    )
    url: Mapped[str] = mapped_column(
        String(2048),
        nullable=False,
        doc="Full video URL.",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Video description.",
    )
    duration_seconds: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        doc="Duration in seconds.",
    )
    view_count: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
        doc="View count at time of scrape.",
    )
    like_count: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
        doc="Like count at time of scrape.",
    )
    comment_count: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
        doc="Comment count at time of scrape.",
    )
    published_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        index=True,
        doc="Original publish date on the platform.",
    )
    thumbnail_url: Mapped[str | None] = mapped_column(
        String(2048),
        nullable=True,
        doc="Thumbnail image URL.",
    )
    metadata_: Mapped[dict | None] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        doc="Platform-specific extra fields.",
    )

    # ── Relationships ──────────────────────────────────────────────────────────
    channel: Mapped["Channel"] = relationship(  # noqa: F821
        "Channel",
        back_populates="videos",
        lazy="select",
    )
    transcripts: Mapped[list["VideoTranscript"]] = relationship(  # noqa: F821
        "VideoTranscript",
        back_populates="video",
        cascade="all, delete-orphan",
        lazy="select",
        order_by="VideoTranscript.start_time",
    )
    scenes: Mapped[list["VideoScene"]] = relationship(  # noqa: F821
        "VideoScene",
        back_populates="video",
        cascade="all, delete-orphan",
        lazy="select",
        order_by="VideoScene.scene_index",
    )
    events: Mapped[list["VideoEvent"]] = relationship(  # noqa: F821
        "VideoEvent",
        back_populates="video",
        cascade="all, delete-orphan",
        lazy="select",
        order_by="VideoEvent.timestamp",
    )
