"""Job repository — CRUD + status/type/priority queries."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import JobStatus, JobType
from app.models.job import Job
from app.repositories.base_repository import BaseRepository


class JobRepository(BaseRepository[Job]):
    """Repository for Job CRUD and queue-oriented queries.

    Args:
        session: Async database session for the current transaction.
    """

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Job, session)

    async def list_by_status(
        self,
        status: JobStatus | str,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Job]:
        """Return jobs filtered by status, ordered by priority desc then created_at asc.

        Args:
            status: JobStatus value to filter by.
            limit: Maximum number of results.
            offset: Number of results to skip.

        Returns:
            List of Job instances.
        """
        stmt = (
            select(Job)
            .where(Job.status == str(status))
            .order_by(Job.priority.desc(), Job.created_at.asc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def list_by_project(
        self,
        project_id: str,
        *,
        status: JobStatus | str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Job]:
        """Return jobs for a project, optionally filtered by status.

        Args:
            project_id: Parent project UUID.
            status: Optional JobStatus to filter by.
            limit: Maximum number of results.
            offset: Number of results to skip.

        Returns:
            List of Job instances ordered newest first.
        """
        stmt = (
            select(Job)
            .where(Job.project_id == project_id)
            .order_by(Job.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        if status is not None:
            stmt = stmt.where(Job.status == str(status))
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_pending(self, *, limit: int = 10) -> list[Job]:
        """Return pending jobs ordered by priority desc then created_at asc.

        Used by the job worker to dequeue the next batch.

        Args:
            limit: Maximum number of jobs to fetch.

        Returns:
            List of pending Job instances.
        """
        return await self.list_by_status(JobStatus.PENDING, limit=limit)

    async def get_retryable(self) -> list[Job]:
        """Return failed jobs that have not exhausted their retry budget.

        Returns:
            List of Job instances where status=failed and retry_count < max_retries.
        """
        stmt = select(Job).where(
            Job.status == JobStatus.FAILED,
            Job.retry_count < Job.max_retries,
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def count_by_status(self, status: JobStatus | str) -> int:
        """Count jobs with a given status.

        Args:
            status: JobStatus value to count.

        Returns:
            Integer count.
        """
        return await self.count(status=str(status))
