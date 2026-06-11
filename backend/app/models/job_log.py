"""JobLog ORM model."""

from sqlalchemy import JSON, String, Text, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants import JobLogLevel
from app.models.base import TimestampedBase


class JobLog(TimestampedBase):
    """A single log entry emitted by a job worker.

    Job logs provide a structured audit trail of worker activity:
    progress updates, warnings, and error details.  They are append-only
    and deleted when the parent job is deleted.
    """

    __tablename__ = "job_logs"

    job_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("jobs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        doc="Parent job this log entry belongs to.",
    )
    level: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default=JobLogLevel.INFO,
        server_default=JobLogLevel.INFO,
        doc="Severity level from JobLogLevel enum: info | warning | error.",
    )
    message: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        doc="Human-readable log message.",
    )
    data: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        doc="Optional structured context to accompany the message.",
    )

    # ── Relationships ──────────────────────────────────────────────────────────
    job: Mapped["Job"] = relationship(  # noqa: F821
        "Job",
        back_populates="logs",
        lazy="select",
    )
