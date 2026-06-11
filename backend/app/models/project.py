"""Project ORM model."""

from sqlalchemy import JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants import ProjectStatus
from app.models.base import TimestampedBase


class Project(TimestampedBase):
    """Represents a creator's video project workspace.

    A project groups assets, jobs, and analysis results for a single
    content initiative (e.g. a channel analysis, a gameplay session).
    """

    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        doc="Human-readable project name.",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Optional longer description of the project's purpose.",
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=ProjectStatus.DRAFT,
        server_default=ProjectStatus.DRAFT,
        doc="Lifecycle status: draft | active | archived.",
    )
    metadata_: Mapped[dict | None] = mapped_column(
        "metadata",
        JSON,
        nullable=True,
        doc="Extensible JSON bag for future AI-generated data.",
    )

    # ── Relationships ──────────────────────────────────────────────────────────
    assets: Mapped[list["Asset"]] = relationship(  # noqa: F821
        "Asset",
        back_populates="project",
        cascade="all, delete-orphan",
        lazy="select",
    )
    jobs: Mapped[list["Job"]] = relationship(  # noqa: F821
        "Job",
        back_populates="project",
        cascade="all, delete-orphan",
        lazy="select",
    )
