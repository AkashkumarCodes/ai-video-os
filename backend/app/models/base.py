"""
Base declarative class and shared mixins for all ORM models.

All tables inherit TimestampedBase which provides:
  - id          UUID primary key (Python-generated, stored as VARCHAR(36))
  - created_at  DateTime set on INSERT
  - updated_at  DateTime set on INSERT and updated on every UPDATE
"""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, String, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """Project-wide declarative base.

    All ORM models must inherit from this class so Alembic autogenerate
    can discover them via Base.metadata.
    """


class TimestampedBase(Base):
    """Abstract base adding UUID primary key and audit timestamps.

    Subclasses must declare __tablename__ and their own columns.
    This class is marked abstract so SQLAlchemy does not create a table for it.
    """

    __abstract__ = True

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=lambda: str(uuid.uuid4()),
        doc="UUID primary key stored as VARCHAR(36).",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        doc="Timestamp when the row was inserted.",
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
        doc="Timestamp of the last UPDATE; mirrors created_at on first insert.",
    )

    def __repr__(self) -> str:
        return f"<{self.__class__.__name__} id={self.id!r}>"
