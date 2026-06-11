"""ChannelAnalysis ORM model — result of analyzing a channel."""

from sqlalchemy import Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import TimestampedBase


class ChannelAnalysis(TimestampedBase):
    """Stored result of a channel analysis run.

    In Phase 8A all numeric fields are set to placeholder values.
    Real values arrive when yt-dlp + Claude API integration is added.
    """

    __tablename__ = "channel_analyses"

    channel_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("channels.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="Channel that was analysed.",
    )
    job_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("jobs.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="Job that produced this analysis.",
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default="pending",
        server_default="pending",
        doc="Analysis status: pending | completed | error.",
    )
    summary: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Human-readable summary of the channel.",
    )
    top_topics: Mapped[list | None] = mapped_column(
        JSON,
        nullable=True,
        doc="Top topics/themes found in the channel content.",
    )
    content_patterns: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        doc="Detected content patterns (format, structure, style).",
    )
    posting_frequency_days: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        doc="Average days between uploads.",
    )
    avg_view_count: Mapped[float | None] = mapped_column(
        Float,
        nullable=True,
        doc="Average views per video.",
    )
    total_videos_analyzed: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
        doc="Number of videos included in this analysis.",
    )
    error_message: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Error detail if status=error.",
    )
    raw_result: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        doc="Full raw result payload from the analysis worker.",
    )
    content_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        default="videos",
        server_default="videos",
        doc="Content type fetched: videos | shorts | lives | all",
    )
    collection_report: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        doc="Collection stats: requested/found/stored/failed/success_rate.",
    )

    # ── Relationships ──────────────────────────────────────────────────────────
    channel: Mapped["Channel"] = relationship(  # noqa: F821
        "Channel",
        back_populates="analyses",
        lazy="select",
    )
