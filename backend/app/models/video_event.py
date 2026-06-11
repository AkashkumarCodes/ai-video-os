"""VideoEvent ORM model — stores rule-based events detected in a channel video."""

from sqlalchemy import Float, ForeignKey, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import TimestampedBase


class VideoEvent(TimestampedBase):
    """A single rule-based event detected within a channel video.

    Event types are defined in constants.VideoEventType.
    Detection is purely rule-based — no LLM or external API.
    """

    __tablename__ = "video_events"

    video_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("channel_videos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="Parent ChannelVideo UUID.",
    )
    timestamp: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Event timestamp in seconds from video start.",
    )
    event_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        doc="Event type from VideoEventType enum (HOOK, CUT, CTA, etc.).",
    )
    confidence: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        doc="Rule-based confidence score [0.0, 1.0] for this event.",
    )
    metadata_: Mapped[dict | None] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        doc="Supporting data used by the detection rule (e.g. keyword matches).",
    )

    video: Mapped["ChannelVideo"] = relationship(  # noqa: F821
        "ChannelVideo",
        back_populates="events",
        lazy="select",
    )
