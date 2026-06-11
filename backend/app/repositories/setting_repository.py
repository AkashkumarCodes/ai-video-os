"""Setting repository — key-based lookup and upsert."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.setting import Setting
from app.repositories.base_repository import BaseRepository


class SettingRepository(BaseRepository[Setting]):
    """Repository for runtime configuration key-value pairs.

    Args:
        session: Async database session for the current transaction.
    """

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Setting, session)

    async def get_by_key(self, key: str) -> Setting | None:
        """Fetch a setting by its unique key.

        Args:
            key: The setting key string.

        Returns:
            The Setting instance, or None if not found.
        """
        stmt = select(Setting).where(Setting.key == key)
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def upsert(self, key: str, value: object, description: str | None = None) -> Setting:
        """Insert or update a setting by key.

        If a setting with the given key already exists, its value (and
        optionally description) is updated.  Otherwise a new row is created.

        Args:
            key: Unique setting key.
            value: JSON-serialisable value.
            description: Optional human-readable description.

        Returns:
            The created or updated Setting instance.
        """
        existing = await self.get_by_key(key)
        if existing is not None:
            update_data: dict = {"value": value}
            if description is not None:
                update_data["description"] = description
            return await self.update(existing.id, update_data)  # type: ignore[return-value]
        create_data: dict = {"key": key, "value": value}
        if description is not None:
            create_data["description"] = description
        return await self.create(create_data)

    async def get_all_as_dict(self) -> dict[str, object]:
        """Return all settings as a plain {key: value} dictionary.

        Returns:
            Dict mapping every setting key to its JSON value.
        """
        settings = await self.list(limit=10000)
        return {s.key: s.value for s in settings}
