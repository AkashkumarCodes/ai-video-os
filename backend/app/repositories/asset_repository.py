"""Asset repository — CRUD + project-scoped queries."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import AssetType
from app.models.asset import Asset
from app.repositories.base_repository import BaseRepository


class AssetRepository(BaseRepository[Asset]):
    """Repository for Asset CRUD and project-scoped queries.

    Args:
        session: Async database session for the current transaction.
    """

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Asset, session)

    async def list_by_project(
        self,
        project_id: str,
        *,
        asset_type: AssetType | str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Asset]:
        """Return assets belonging to a project, optionally filtered by type.

        Args:
            project_id: Parent project UUID.
            asset_type: Optional AssetType to filter by.
            limit: Maximum number of results.
            offset: Number of results to skip.

        Returns:
            List of Asset instances ordered by created_at desc.
        """
        stmt = (
            select(Asset)
            .where(Asset.project_id == project_id)
            .order_by(Asset.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        if asset_type is not None:
            stmt = stmt.where(Asset.type == str(asset_type))
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def count_by_project(self, project_id: str) -> int:
        """Count all assets belonging to a project.

        Args:
            project_id: Parent project UUID.

        Returns:
            Integer count of assets.
        """
        return await self.count(project_id=project_id)

    async def list_by_type(
        self,
        asset_type: AssetType | str,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Asset]:
        """Return all assets of a given type across all projects.

        Args:
            asset_type: AssetType value to filter by.
            limit: Maximum number of results.
            offset: Number of results to skip.

        Returns:
            List of Asset instances ordered by created_at desc.
        """
        stmt = (
            select(Asset)
            .where(Asset.type == str(asset_type))
            .order_by(Asset.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
