"""SystemEvent repository — append-only audit trail queries."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import EventType
from app.models.system_event import SystemEvent
from app.repositories.base_repository import BaseRepository


class SystemEventRepository(BaseRepository[SystemEvent]):
    """Repository for the immutable system event audit trail.

    System events are never updated or deleted individually; they are
    written once and queried for audit, activity feed, and analytics.

    Args:
        session: Async database session for the current transaction.
    """

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(SystemEvent, session)

    async def list_by_entity(
        self,
        entity_type: str,
        entity_id: str,
        *,
        limit: int = 100,
        offset: int = 0,
    ) -> list[SystemEvent]:
        """Return all events for a specific entity ordered newest first.

        Args:
            entity_type: Entity kind (e.g. "project", "job", "asset").
            entity_id: UUID of the entity.
            limit: Maximum number of results.
            offset: Number of results to skip.

        Returns:
            List of SystemEvent instances.
        """
        stmt = (
            select(SystemEvent)
            .where(
                SystemEvent.entity_type == entity_type,
                SystemEvent.entity_id == entity_id,
            )
            .order_by(SystemEvent.created_at.desc(), SystemEvent.id.asc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def list_by_event_type(
        self,
        event_type: EventType | str,
        *,
        limit: int = 100,
        offset: int = 0,
    ) -> list[SystemEvent]:
        """Return events of a specific type ordered newest first.

        Args:
            event_type: EventType value to filter by.
            limit: Maximum number of results.
            offset: Number of results to skip.

        Returns:
            List of SystemEvent instances.
        """
        stmt = (
            select(SystemEvent)
            .where(SystemEvent.event_type == str(event_type))
            .order_by(SystemEvent.created_at.desc(), SystemEvent.id.asc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def record(
        self,
        event_type: EventType | str,
        *,
        entity_type: str | None = None,
        entity_id: str | None = None,
        data: dict | None = None,
    ) -> SystemEvent:
        """Convenience method to emit a new audit event.

        Args:
            event_type: EventType value describing what happened.
            entity_type: Optional kind of entity affected.
            entity_id: Optional UUID of the affected entity.
            data: Optional structured context dict.

        Returns:
            The created SystemEvent instance.
        """
        return await self.create(
            {
                "event_type": str(event_type),
                "entity_type": entity_type,
                "entity_id": entity_id,
                "data": data,
            }
        )
