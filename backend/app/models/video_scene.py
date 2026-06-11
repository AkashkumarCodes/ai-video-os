"""VideoScene ORM model — stores detected scene boundaries for a channel video."""

from sqlalchemy import Float, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import TimestampedBase


class VideoScene(TimestampedBase):
    """A detected scene within a channel video.

    Produced by PySceneDetect; each row represents one continuous shot
    or scene between two detected cut points.
    """

    __tablename__ = "video_scenes"

    video_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("channel_videos.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="Parent ChannelVideo UUID.",
    )
    scene_index: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        doc="Zero-based ordinal position of this scene within the video.",
    )
    start_time: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Scene start time in seconds from video start.",
    )
    end_time: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        doc="Scene end time in seconds from video start.",
    )
    scene_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        doc="Classified scene type (e.g. 'talking_head', 'broll', 'text_overlay').",
    )
    metadata_: Mapped[dict | None] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        doc="Additional scene metadata (frame stats, histogram, etc.).",
    )

    video: Mapped["ChannelVideo"] = relationship(  # noqa: F821
        "ChannelVideo",
        back_populates="scenes",
        lazy="select",
    )
