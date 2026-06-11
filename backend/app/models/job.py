"""Job ORM model."""

from sqlalchemy import Integer, JSON, String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants import JobStatus
from app.models.base import TimestampedBase


class Job(TimestampedBase):
    """A background processing task in the job queue.

    Jobs represent units of work dispatched to the async worker — channel
    analysis, gameplay processing, render requests, etc.  The payload/result
    columns store structured data so the worker never needs to re-query.
    """

    __tablename__ = "jobs"

    project_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("projects.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        doc="Associated project; NULL for system-level jobs.",
    )
    type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        doc="Job type from JobType enum (e.g. analyze_channel).",
    )
    status: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        default=JobStatus.PENDING,
        server_default=JobStatus.PENDING,
        index=True,
        doc="Lifecycle status from JobStatus enum.",
    )
    priority: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
        doc="Higher value = higher priority; default 0.",
    )
    payload: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        doc="Input parameters for the worker.",
    )
    result: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        doc="Structured output written by the worker on completion.",
    )
    error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Last error message; set when status transitions to failed.",
    )
    retry_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
        doc="Number of times this job has been retried.",
    )
    max_retries: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=3,
        server_default="3",
        doc="Maximum allowed retries before the job is marked failed.",
    )

    # ── Relationships ──────────────────────────────────────────────────────────
    project: Mapped["Project | None"] = relationship(  # noqa: F821
        "Project",
        back_populates="jobs",
        lazy="select",
    )
    logs: Mapped[list["JobLog"]] = relationship(  # noqa: F821
        "JobLog",
        back_populates="job",
        cascade="all, delete-orphan",
        lazy="select",
        order_by="JobLog.created_at",
    )
