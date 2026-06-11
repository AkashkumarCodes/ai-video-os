"""
Generic async repository base.

Provides typed CRUD operations, pagination, and filtering for all
SQLAlchemy models.  Entity-specific repositories inherit this class
and add domain queries on top.

Architecture:
    BaseRepository[T]          ← generic async CRUD + pagination
        ├── ProjectRepository  ← project-specific queries
        ├── AssetRepository    ← asset + project-scoped queries
        ├── JobRepository      ← job status/type/priority queries
        ├── JobLogRepository   ← append-only job log queries
        ├── SettingRepository  ← key-based lookup + upsert
        └── SystemEventRepository ← append-only audit trail queries
"""

import uuid
from typing import Any, Generic, Type, TypeVar

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.base import TimestampedBase

T = TypeVar("T", bound=TimestampedBase)


class BaseRepository(Generic[T]):
    """Generic async CRUD repository for a SQLAlchemy model.

    Args:
        model: The SQLAlchemy model class this repository manages.
        session: The async session for the current request/transaction.

    Example::

        repo = ProjectRepository(session)
        project = await repo.get("some-uuid")
        projects = await repo.list(limit=20, offset=0)
    """

    def __init__(self, model: Type[T], session: AsyncSession) -> None:
        self._model = model
        self._session = session

    # ── Read ──────────────────────────────────────────────────────────────────

    async def get(self, id: str) -> T | None:
        """Fetch a single record by primary key.

        Args:
            id: UUID string primary key.

        Returns:
            The model instance, or None if not found.
        """
        result = await self._session.execute(
            select(self._model).where(self._model.id == id)
        )
        return result.scalar_one_or_none()

    async def list(
        self,
        *,
        limit: int = 50,
        offset: int = 0,
        order_by: str = "created_at",
        **filters: Any,
    ) -> list[T]:
        """List records with optional equality filters and pagination.

        Args:
            limit: Maximum number of records to return (default 50).
            offset: Number of records to skip (default 0).
            order_by: Column name to order results by (default created_at).
            **filters: Column=value pairs applied as equality WHERE clauses.

        Returns:
            List of model instances (may be empty).
        """
        stmt = select(self._model)
        stmt = self._apply_filters(stmt, filters)
        order_col = getattr(self._model, order_by, self._model.created_at)
        stmt = stmt.order_by(order_col).limit(limit).offset(offset)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def count(self, **filters: Any) -> int:
        """Count records matching equality filters.

        Args:
            **filters: Column=value pairs applied as equality WHERE clauses.

        Returns:
            Integer count of matching rows.
        """
        stmt = select(func.count()).select_from(self._model)
        stmt = self._apply_filters(stmt, filters)
        result = await self._session.execute(stmt)
        return result.scalar_one()

    async def exists(self, id: str) -> bool:
        """Check whether a record with the given id exists.

        Args:
            id: UUID string primary key.

        Returns:
            True if the record exists, False otherwise.
        """
        stmt = select(func.count()).select_from(self._model).where(
            self._model.id == id
        )
        result = await self._session.execute(stmt)
        return result.scalar_one() > 0

    # ── Write ─────────────────────────────────────────────────────────────────

    async def create(self, data: dict[str, Any]) -> T:
        """Insert a new record.

        Generates a UUID id if not provided in data.

        Args:
            data: Column values for the new row.

        Returns:
            The newly created and flushed model instance.
        """
        if "id" not in data:
            data = {"id": str(uuid.uuid4()), **data}
        instance = self._model(**data)
        self._session.add(instance)
        await self._session.flush()
        await self._session.refresh(instance)
        return instance

    async def update(self, id: str, data: dict[str, Any]) -> T | None:
        """Update an existing record by primary key.

        Args:
            id: UUID string primary key.
            data: Column values to update (partial update supported).

        Returns:
            The updated model instance, or None if the id was not found.
        """
        instance = await self.get(id)
        if instance is None:
            return None
        for key, value in data.items():
            setattr(instance, key, value)
        self._session.add(instance)
        await self._session.flush()
        await self._session.refresh(instance)
        return instance

    async def delete(self, id: str) -> bool:
        """Delete a record by primary key.

        Args:
            id: UUID string primary key.

        Returns:
            True if a record was deleted, False if not found.
        """
        instance = await self.get(id)
        if instance is None:
            return False
        await self._session.delete(instance)
        await self._session.flush()
        return True

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _apply_filters(self, stmt: Any, filters: dict[str, Any]) -> Any:
        """Apply equality WHERE clauses from a dict of column=value pairs.

        Unknown column names are silently ignored to avoid AttributeErrors
        when callers pass extra kwargs.

        Args:
            stmt: The SELECT statement to filter.
            filters: Mapping of column name → value.

        Returns:
            The modified SELECT statement.
        """
        for col_name, value in filters.items():
            col = getattr(self._model, col_name, None)
            if col is not None and value is not None:
                stmt = stmt.where(col == value)
        return stmt
