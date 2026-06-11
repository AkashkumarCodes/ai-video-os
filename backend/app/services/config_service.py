"""Config service — runtime key-value configuration backed by the database."""

from typing import Any

from loguru import logger

from app.repositories import SettingRepository


class ConfigService:
    """Provides get/set access to the settings table.

    Settings are persisted per-row as JSON values, making them suitable for
    runtime feature flags, thresholds, and system-level configuration that
    should survive restarts.

    Args:
        repo: SettingRepository bound to the current database session.
    """

    def __init__(self, repo: SettingRepository) -> None:
        self._repo = repo

    async def get(self, key: str) -> Any | None:
        """Return the value for a setting key, or None if not set.

        Args:
            key: Setting key string.

        Returns:
            The stored JSON value, or None.
        """
        setting = await self._repo.get_by_key(key)
        return setting.value if setting is not None else None

    async def require(self, key: str) -> Any:
        """Return a setting value, raising if the key is not set.

        Args:
            key: Setting key string.

        Returns:
            The stored JSON value.

        Raises:
            KeyError: If the key does not exist in the database.
        """
        value = await self.get(key)
        if value is None:
            raise KeyError(f"Required setting {key!r} is not configured")
        return value

    async def set(self, key: str, value: Any, description: str | None = None) -> None:
        """Create or update a setting by key.

        Args:
            key: Setting key string.
            value: JSON-serialisable value to store.
            description: Optional human-readable description (only applied on create
                or when explicitly passed).
        """
        await self._repo.upsert(key, value, description)
        logger.debug("Config set key={}", key)

    async def get_all(self) -> dict[str, Any]:
        """Return all settings as a plain key → value dict.

        Returns:
            Dict of every setting key mapped to its value.
        """
        return await self._repo.get_all_as_dict()
