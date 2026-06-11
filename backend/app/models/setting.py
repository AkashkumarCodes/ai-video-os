"""Setting ORM model."""

from sqlalchemy import JSON, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import TimestampedBase


class Setting(TimestampedBase):
    """A runtime configuration key-value pair stored in the database.

    Settings are managed by ConfigService and support feature flags,
    global parameters, and any runtime-tunable configuration that should
    survive application restarts.
    """

    __tablename__ = "settings"
    __table_args__ = (UniqueConstraint("key", name="uq_settings_key"),)

    key: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
        doc="Unique setting key (e.g. 'feature.channel_analysis').",
    )
    value: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
        doc="JSON-encoded value; supports strings, numbers, booleans, and objects.",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        doc="Human-readable description of what this setting controls.",
    )
