"""Asset ORM model."""

from sqlalchemy import BigInteger, JSON, String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants import AssetType
from app.models.base import TimestampedBase


class Asset(TimestampedBase):
    """A file or data artifact associated with a project.

    Assets track the storage path and metadata for every file the platform
    manages — raw video footage, transcripts, analysis JSON, blueprints, etc.
    """

    __tablename__ = "assets"

    project_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
        doc="Parent project; NULL allowed for orphaned/system assets.",
    )
    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Human-readable asset name (e.g. filename or display label).",
    )
    type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        doc="Asset category from AssetType enum.",
    )
    path: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        doc="Relative path under the DATA_ROOT directory.",
    )
    size_bytes: Mapped[int | None] = mapped_column(
        BigInteger,
        nullable=True,
        doc="File size in bytes; NULL until the file is fully written.",
    )
    mime_type: Mapped[str | None] = mapped_column(
        String(127),
        nullable=True,
        doc="MIME type of the stored file (e.g. video/mp4, application/json).",
    )
    metadata_: Mapped[dict | None] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        doc="Extensible JSON bag for asset-specific attributes.",
    )

    # ── Relationships ──────────────────────────────────────────────────────────
    project: Mapped["Project | None"] = relationship(  # noqa: F821
        "Project",
        back_populates="assets",
        lazy="select",
    )
