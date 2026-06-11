"""JobLog repository — append-only job log queries."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import JobLogLevel
from app.models.job_log import JobLog
from app.repositories.base_repository import BaseRepository


class JobLogRepository(BaseRepository[JobLog]):
    """Repository for JobLog — append-only log entries per job.

    JobLogs are never updated, only created and (cascade) deleted with
    their parent job.

    Args:
        session: Async database session for the current transaction.
    """

    def __init__(self, session: AsyncSession) -> None:
        super().__init__(JobLog, session)

    async def list_by_job(
        self,
        job_id: str,
        *,
        level: JobLogLevel | str | None = None,
        limit: int = 200,
        offset: int = 0,
    ) -> list[JobLog]:
        """Return log entries for a job, ordered chronologically.

        Args:
            job_id: Parent job UUID.
            level: Optional JobLogLevel to filter by severity.
            limit: Maximum number of entries to return.
            offset: Number of entries to skip.

        Returns:
            List of JobLog instances oldest-first.
        """
        stmt = (
            select(JobLog)
            .where(JobLog.job_id == job_id)
            .order_by(JobLog.created_at.asc())
            .limit(limit)
            .offset(offset)
        )
        if level is not None:
            stmt = stmt.where(JobLog.level == str(level))
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def count_by_job(self, job_id: str) -> int:
        """Count log entries for a job.

        Args:
            job_id: Parent job UUID.

        Returns:
            Integer count.
        """
        return await self.count(job_id=job_id)
