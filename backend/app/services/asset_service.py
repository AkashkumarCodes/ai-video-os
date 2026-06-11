"""Asset service — asset registration and storage coordination."""

from loguru import logger

from app.constants import AssetType, EventType
from app.models.asset import Asset
from app.repositories import AssetRepository, SystemEventRepository
from app.services.storage_service import StorageService


class AssetService:
    """Manages asset metadata records and coordinates with StorageService.

    File upload (HTTP multipart) is handled at the route layer.  This service
    registers already-saved files and manages their lifecycle: listing,
    metadata retrieval, and deletion (DB record + disk file).

    Args:
        assets: AssetRepository bound to the current session.
        events: SystemEventRepository bound to the same session.
        storage: StorageService for filesystem operations.
    """

    def __init__(
        self,
        assets: AssetRepository,
        events: SystemEventRepository,
        storage: StorageService,
    ) -> None:
        self._assets = assets
        self._events = events
        self._storage = storage

    async def register(
        self,
        project_id: str | None,
        name: str,
        asset_type: str,
        path: str,
        *,
        size_bytes: int | None = None,
        mime_type: str | None = None,
        metadata: dict | None = None,
    ) -> Asset:
        """Register a file that has already been written to storage.

        Args:
            project_id: Parent project UUID, or None for system assets.
            name: Human-readable asset name.
            asset_type: AssetType value.
            path: Relative path from the storage root.
            size_bytes: Optional file size in bytes.
            mime_type: Optional MIME type string.
            metadata: Optional extensible JSON payload.

        Returns:
            The newly created Asset instance.
        """
        data: dict = {
            "project_id": project_id,
            "name": name,
            "type": str(asset_type),
            "path": path,
        }
        if size_bytes is not None:
            data["size_bytes"] = size_bytes
        if mime_type is not None:
            data["mime_type"] = mime_type
        if metadata is not None:
            data["metadata_"] = metadata

        asset = await self._assets.create(data)
        await self._events.record(
            EventType.ASSET_UPLOADED,
            entity_type="asset",
            entity_id=asset.id,
            data={"name": name, "type": str(asset_type), "project_id": project_id},
        )
        logger.info("Asset registered id={} name={!r} type={}", asset.id, name, asset_type)
        return asset

    async def get(self, asset_id: str) -> Asset | None:
        """Fetch an asset by ID.

        Args:
            asset_id: Asset UUID.

        Returns:
            Asset instance or None if not found.
        """
        return await self._assets.get(asset_id)

    async def list_by_project(
        self,
        project_id: str,
        *,
        asset_type: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Asset]:
        """List assets for a project, optionally filtered by type.

        Args:
            project_id: Parent project UUID.
            asset_type: Optional AssetType to filter by.
            limit: Maximum number of results.
            offset: Number of results to skip.

        Returns:
            List of Asset instances ordered newest first.
        """
        return await self._assets.list_by_project(
            project_id,
            asset_type=asset_type,
            limit=limit,
            offset=offset,
        )

    async def count_by_project(self, project_id: str) -> int:
        """Count assets belonging to a project.

        Args:
            project_id: Project UUID.

        Returns:
            Integer count.
        """
        return await self._assets.count_by_project(project_id)

    async def delete(self, asset_id: str) -> bool:
        """Delete an asset record and its file on disk.

        Deletes the database row regardless of whether the file exists on disk;
        a missing file is not treated as an error.

        Args:
            asset_id: Asset UUID.

        Returns:
            True if the asset record existed and was deleted, False otherwise.
        """
        asset = await self._assets.get(asset_id)
        if asset is None:
            return False

        # Remove from disk first — if this fails the DB record is not deleted
        if self._storage.file_exists(asset.path):
            self._storage.delete_file(asset.path)

        deleted = await self._assets.delete(asset_id)
        if deleted:
            await self._events.record(
                EventType.ASSET_DELETED,
                entity_type="asset",
                entity_id=asset_id,
                data={"path": asset.path},
            )
            logger.info("Asset deleted id={} path={}", asset_id, asset.path)
        return deleted
