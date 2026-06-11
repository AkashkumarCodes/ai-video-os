"""SystemEvent ORM model."""

from sqlalchemy import JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import TimestampedBase


class SystemEvent(TimestampedBase):
    """An immutable audit trail entry for significant platform events.

    System events are written on every state change (project created,
    job completed, asset uploaded, etc.) and are never updated or deleted.
    They power audit logs, activity feeds, and future analytics.
    """

    __tablename__ = "system_events"

    event_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        doc="Event type from EventType enum (e.g. JOB_COMPLETED).",
    )
    entity_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        index=True,
        doc="Kind of entity the event relates to (project, asset, job, system).",
    )
    entity_id: Mapped[str | None] = mapped_column(
        String(36),
        nullable=True,
        index=True,
        doc="UUID of the related entity; not a FK so events survive entity deletion.",
    )
    data: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        doc="Arbitrary structured context captured at the time of the event.",
    )
