"""Job service — job lifecycle management and structured logging."""

from loguru import logger

from app.constants import EventType, JobLogLevel, JobStatus
from app.models.job import Job
from app.models.job_log import JobLog
from app.repositories import JobLogRepository, JobRepository, SystemEventRepository


class JobService:
    """Manages the full lifecycle of background jobs.

    Responsible for creating jobs, driving status transitions, recording
    per-job log entries, and emitting system events at each state change.

    Status transitions:
        PENDING → RUNNING → COMPLETED
                          → FAILED → PENDING (retry)

    Args:
        jobs: JobRepository bound to the current session.
        job_logs: JobLogRepository bound to the same session.
        events: SystemEventRepository bound to the same session.
    """

    def __init__(
        self,
        jobs: JobRepository,
        job_logs: JobLogRepository,
        events: SystemEventRepository,
    ) -> None:
        self._jobs = jobs
        self._job_logs = job_logs
        self._events = events

    # ── Queries ────────────────────────────────────────────────────────────────

    async def get(self, job_id: str) -> Job | None:
        """Fetch a job by ID.

        Args:
            job_id: Job UUID.

        Returns:
            Job instance or None if not found.
        """
        return await self._jobs.get(job_id)

    async def list_by_status(
        self,
        status: str,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Job]:
        """List jobs filtered by status.

        Args:
            status: JobStatus value to filter by.
            limit: Maximum number of results.
            offset: Number of results to skip.

        Returns:
            List of Job instances ordered by priority desc, created_at asc.
        """
        return await self._jobs.list_by_status(status, limit=limit, offset=offset)

    async def list_by_project(
        self,
        project_id: str,
        *,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Job]:
        """List jobs for a project, optionally filtered by status.

        Args:
            project_id: Parent project UUID.
            status: Optional JobStatus to filter by.
            limit: Maximum number of results.
            offset: Number of results to skip.

        Returns:
            List of Job instances ordered newest first.
        """
        return await self._jobs.list_by_project(
            project_id, status=status, limit=limit, offset=offset
        )

    # ── Mutations ──────────────────────────────────────────────────────────────

    async def create_job(
        self,
        job_type: str,
        *,
        project_id: str | None = None,
        payload: dict | None = None,
        priority: int = 0,
        max_retries: int = 3,
    ) -> Job:
        """Create and enqueue a new job with PENDING status.

        Args:
            job_type: JobType value describing the work to perform.
            project_id: Optional parent project UUID.
            payload: Optional input parameters for the worker.
            priority: Dispatch priority; higher values run first.
            max_retries: Maximum retry attempts before permanent failure.

        Returns:
            The newly created Job instance.
        """
        data: dict = {
            "type": str(job_type),
            "status": JobStatus.PENDING,
            "priority": priority,
            "max_retries": max_retries,
        }
        if project_id is not None:
            data["project_id"] = project_id
        if payload is not None:
            data["payload"] = payload

        job = await self._jobs.create(data)
        await self._events.record(
            EventType.JOB_CREATED,
            entity_type="job",
            entity_id=job.id,
            data={"type": str(job_type), "project_id": project_id, "priority": priority},
        )
        logger.info("Job created id={} type={} priority={}", job.id, job_type, priority)
        return job

    async def mark_running(self, job_id: str) -> Job:
        """Transition a job from PENDING to RUNNING.

        Args:
            job_id: Job UUID.

        Returns:
            Updated Job instance.

        Raises:
            ValueError: If the job does not exist.
        """
        job = await self._jobs.update(job_id, {"status": JobStatus.RUNNING})
        if job is None:
            raise ValueError(f"Job {job_id!r} not found")
        await self._events.record(
            EventType.JOB_STARTED, entity_type="job", entity_id=job_id
        )
        logger.info("Job running id={}", job_id)
        return job

    async def mark_completed(self, job_id: str, result: dict | None = None) -> Job:
        """Transition a job to COMPLETED and store its result.

        Args:
            job_id: Job UUID.
            result: Optional structured output from the worker.

        Returns:
            Updated Job instance.

        Raises:
            ValueError: If the job does not exist.
        """
        update: dict = {"status": JobStatus.COMPLETED}
        if result is not None:
            update["result"] = result
        job = await self._jobs.update(job_id, update)
        if job is None:
            raise ValueError(f"Job {job_id!r} not found")
        await self._events.record(
            EventType.JOB_COMPLETED, entity_type="job", entity_id=job_id
        )
        logger.info("Job completed id={}", job_id)
        return job

    async def mark_failed(self, job_id: str, error: str) -> Job:
        """Transition a job to FAILED and store the error message.

        Args:
            job_id: Job UUID.
            error: Human-readable error description.

        Returns:
            Updated Job instance.

        Raises:
            ValueError: If the job does not exist.
        """
        job = await self._jobs.update(job_id, {"status": JobStatus.FAILED, "error": error})
        if job is None:
            raise ValueError(f"Job {job_id!r} not found")
        await self._events.record(
            EventType.JOB_FAILED,
            entity_type="job",
            entity_id=job_id,
            data={"error": error},
        )
        logger.warning("Job failed id={} error={!r}", job_id, error)
        return job

    async def retry_job(self, job_id: str) -> Job:
        """Reset a failed job to PENDING, incrementing the retry counter.

        Args:
            job_id: Job UUID.

        Returns:
            Updated Job instance.

        Raises:
            ValueError: If the job does not exist or has exhausted retries.
        """
        job = await self._jobs.get(job_id)
        if job is None:
            raise ValueError(f"Job {job_id!r} not found")
        if not self.can_retry(job):
            raise ValueError(
                f"Job {job_id!r} cannot be retried "
                f"(status={job.status!r}, retry_count={job.retry_count}, max_retries={job.max_retries})"
            )
        updated = await self._jobs.update(
            job_id,
            {
                "status": JobStatus.PENDING,
                "retry_count": job.retry_count + 1,
                "error": None,
            },
        )
        if updated is None:
            raise ValueError(f"Job {job_id!r} not found")  # pragma: no cover
        await self._events.record(
            EventType.JOB_RETRIED,
            entity_type="job",
            entity_id=job_id,
            data={"retry_count": updated.retry_count},
        )
        logger.info("Job retried id={} attempt={}", job_id, updated.retry_count)
        return updated

    def can_retry(self, job: Job) -> bool:
        return job.status == JobStatus.FAILED and job.retry_count < job.max_retries

    async def cancel_job(self, job_id: str) -> Job:
        """Cancel a pending or running job by transitioning it to FAILED."""
        job = await self._jobs.get(job_id)
        if job is None:
            raise ValueError(f"Job {job_id!r} not found")
        if job.status not in (JobStatus.PENDING, JobStatus.RUNNING):
            raise ValueError(
                f"Job {job_id!r} cannot be cancelled (status={job.status!r})"
            )
        updated = await self._jobs.update(
            job_id, {"status": JobStatus.FAILED, "error": "Cancelled by user"}
        )
        if updated is None:
            raise ValueError(f"Job {job_id!r} not found")
        await self._events.record(
            EventType.JOB_FAILED,
            entity_type="job",
            entity_id=job_id,
            data={"error": "Cancelled by user"},
        )
        logger.info("Job cancelled id={}", job_id)
        return updated

    async def delete_job(self, job_id: str) -> bool:
        """Hard-delete a job and its logs. Running jobs cannot be deleted."""
        job = await self._jobs.get(job_id)
        if job is None:
            raise ValueError(f"Job {job_id!r} not found")
        if job.status == JobStatus.RUNNING:
            raise ValueError(
                f"Job {job_id!r} is currently running — cancel it first"
            )
        logs = await self._job_logs.list_by_job(job_id, limit=10_000)
        for lg in logs:
            await self._job_logs.delete(lg.id)
        deleted = await self._jobs.delete(job_id)
        logger.info("Job deleted id={}", job_id)
        return deleted

    async def log(
        self,
        job_id: str,
        level: str,
        message: str,
        *,
        data: dict | None = None,
    ) -> JobLog:
        """Append a structured log entry to a job's log.

        Args:
            job_id: Parent job UUID.
            level: JobLogLevel value (info / warning / error).
            message: Human-readable log message.
            data: Optional structured context dict.

        Returns:
            The newly created JobLog instance.
        """
        entry_data: dict = {"job_id": job_id, "level": str(level), "message": message}
        if data is not None:
            entry_data["data"] = data
        entry = await self._job_logs.create(entry_data)
        logger.debug("Job log job={} level={} msg={!r}", job_id, level, message)
        return entry
