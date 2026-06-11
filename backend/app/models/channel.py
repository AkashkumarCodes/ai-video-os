"""Channel ORM model — represents a creator channel."""

from sqlalchemy import JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import TimestampedBase


class Channel(TimestampedBase):
    """A creator channel (YouTube or other platform).

    Created when a user submits a channel URL for analysis.
    Status transitions: pending → analyzing → analyzed | error
    """

    __tablename__ = "channels"

    url: Mapped[str] = mapped_column(
        String(2048),
        nullable=False,
        unique=True,
        index=True,
        doc="Full channel URL as submitted by the user.",
    )
    platform: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="youtube",
        server_default="youtube",
        doc="Platform identifier (youtube, twitch, etc.).",
    )
    name: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        doc="Display name discovered during analysis.",
    )
    handle: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        index=True,
        doc="@handle or channel ID from the platform.",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Channel description fetched from platform.",
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="pending",
        server_default="pending",
        index=True,
        doc="Analysis status: pending | analyzing | analyzed | error.",
    )
    subscriber_count: Mapped[int | None] = mapped_column(
        nullable=True,
        doc="Subscriber count at time of last analysis.",
    )
    video_count: Mapped[int | None] = mapped_column(
        nullable=True,
        doc="Total videos on channel at time of last analysis.",
    )
    metadata_: Mapped[dict | None] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        doc="Extensible platform-specific metadata.",
    )

    # ── Relationships ──────────────────────────────────────────────────────────
    videos: Mapped[list["ChannelVideo"]] = relationship(  # noqa: F821
        "ChannelVideo",
        back_populates="channel",
        cascade="all, delete-orphan",
        lazy="select",
        order_by="ChannelVideo.published_at.desc()",
    )
    analyses: Mapped[list["ChannelAnalysis"]] = relationship(  # noqa: F821
        "ChannelAnalysis",
        back_populates="channel",
        cascade="all, delete-orphan",
        lazy="select",
        order_by="ChannelAnalysis.created_at.desc()",
    )
