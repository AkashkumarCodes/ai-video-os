"""VideoTranscript ORM model — stores transcript segments for a channel video."""

from sqlalchemy import Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import TimestampedBase


class VideoTranscript(TimestampedBase):
    """A single transcript segment for a channel video.

    Segments are produced by faster-whisper and stored at word or phrase
    granularity depending on the model configuration.
    """

    __tablename__ = "video_transcripts"

    video_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("channel_videos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="Parent ChannelVideo UUID.",
    )
    start_time: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Segment start time in seconds from video start.",
    )
    end_time: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Segment end time in seconds from video start.",
    )
    text: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        doc="Transcribed text for this segment.",
    )
    confidence: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        doc="Model confidence score [0.0, 1.0] for this segment.",
    )
    speaker: Mapped[str | None] = mapped_column(
        String(200),
        nullable=True,
        doc="Speaker label when diarization is available.",
    )

    video: Mapped["ChannelVideo"] = relationship(  # noqa: F821
        "ChannelVideo",
        back_populates="transcripts",
        lazy="select",
    )
