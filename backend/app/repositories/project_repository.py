"""Project repository — CRUD + status filtering."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import ProjectStatus
from app.models.project import Project
from app.repositories.base_repository import BaseRepository


class ProjectRepository(BaseRepository[Project]):
    """Repository for Project CRUD and domain queries.

    Args:
        session: Async database session for the current transaction.
    """

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Project, session)

    async def get_by_status(
        self,
        status: ProjectStatus | str,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Project]:
        """Return projects filtered by lifecycle status.

        Args:
            status: ProjectStatus value to filter by.
            limit: Maximum number of results.
            offset: Number of results to skip.

        Returns:
            List of matching Project instances ordered by created_at desc.
        """
        stmt = (
            select(Project)
            .where(Project.status == str(status))
            .order_by(Project.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_active(self) -> list[Project]:
        """Return all active projects ordered newest first.

        Returns:
            List of Project instances with status=active.
        """
        return await self.get_by_status(ProjectStatus.ACTIVE)
