"""WorkerManager — owns the worker task pool and the dispatcher.

Lifecycle:
  1. create WorkerManager(session_factory, worker_count)
  2. await manager.start()   # spawns N worker tasks
  3. await manager.stop()    # cancels tasks, waits for clean exit
  4. manager.enqueue(job_id) # schedule a job from a route handler

Usage in main.py lifespan::

    manager = WorkerManager(AsyncSessionLocal, config.JOB_WORKER_COUNT)
    await manager.start()
    app.state.queue = manager
    yield
    await manager.stop()
"""

import asyncio
from collections.abc import Callable

from loguru import logger

from app.queue.dispatcher import Dispatcher
from app.queue.worker import worker_loop


class WorkerManager:
    """Manages N concurrent worker tasks backed by a shared Dispatcher.

    Args:
        session_factory: Callable that returns an async session context manager.
            Passed to each worker so every job gets its own isolated session.
        worker_count: Number of concurrent worker coroutines to spawn.
    """

    def __init__(self, session_factory: Callable, worker_count: int = 2) -> None:
        self._session_factory = session_factory
        self._worker_count = max(1, worker_count)
        self._dispatcher = Dispatcher()
        self._tasks: list[asyncio.Task] = []

    # ── Lifecycle ──────────────────────────────────────────────────────────────

    async def start(self) -> None:
        """Spawn worker tasks; idempotent — safe to call multiple times."""
        if self._tasks:
            logger.debug("WorkerManager already started; ignoring start()")
            return

        for i in range(self._worker_count):
            task = asyncio.create_task(
                worker_loop(self._dispatcher, i, self._session_factory),
                name=f"queue-worker-{i}",
            )
            self._tasks.append(task)

        logger.info("WorkerManager started {} workers", self._worker_count)

    async def stop(self) -> None:
        """Cancel all worker tasks and wait for them to finish.

        Workers in the middle of a job will complete that job only if they
        catch CancelledError on the next queue.get(); a job currently inside
        process_job() may be interrupted.  The DB session for that job will
        be rolled back automatically by the session context manager.
        """
        if not self._tasks:
            return

        logger.info("WorkerManager stopping {} workers", len(self._tasks))
        for task in self._tasks:
            task.cancel()

        results = await asyncio.gather(*self._tasks, return_exceptions=True)
        for i, result in enumerate(results):
            if isinstance(result, Exception) and not isinstance(result, asyncio.CancelledError):
                logger.error("Worker-{} exited with unexpected error: {}", i, result)

        self._tasks.clear()
        logger.info("WorkerManager stopped")

    # ── Dispatch ───────────────────────────────────────────────────────────────

    async def enqueue(self, job_id: str) -> None:
        """Schedule a job for async execution.

        Args:
            job_id: UUID of a PENDING job in the database.
        """
        await self._dispatcher.enqueue(job_id)
        logger.debug("WorkerManager enqueued job_id={}", job_id)

    async def join(self) -> None:
        """Block until every enqueued job has been processed.

        Useful in tests to avoid time-based waits.
        """
        await self._dispatcher.join()

    # ── Introspection ──────────────────────────────────────────────────────────

    @property
    def dispatcher(self) -> Dispatcher:
        """Expose the underlying dispatcher (tests may need direct access)."""
        return self._dispatcher

    def qsize(self) -> int:
        """Pending job count."""
        return self._dispatcher.qsize()

    def is_running(self) -> bool:
        """True if worker tasks are active."""
        return bool(self._tasks) and not all(t.done() for t in self._tasks)

    async def recover_pending_jobs(self, session_factory: Callable | None = None) -> int:
        """Re-enqueue all jobs in PENDING status after a server restart.

        On startup the in-memory queue is empty, but the DB may have jobs
        left in pending state from before the previous shutdown.  This method
        queries for those jobs and pushes their IDs back onto the queue.

        Returns:
            Count of job IDs re-enqueued.
        """
        factory = session_factory or self._session_factory
        from app.constants import JobStatus
        from app.registry import create_registry

        count = 0
        async with factory() as session:
            try:
                registry = create_registry(session)
                svc = registry.job_service
                # Also reset any jobs stuck in RUNNING state from a previous crash
                running_jobs = await svc.list_by_status(JobStatus.RUNNING)
                for job in running_jobs:
                    await svc.mark_failed(job.id, "reset: server restarted while job was running")
                if running_jobs:
                    logger.warning("WorkerManager reset {} stuck RUNNING jobs to failed", len(running_jobs))
                pending_jobs = await svc.list_by_status(JobStatus.PENDING)
                for job in pending_jobs:
                    await self._dispatcher.enqueue(job.id)
                    count += 1
                await session.commit()
            except Exception:
                await session.rollback()
                raise

        if count:
            logger.info("WorkerManager recovered {} pending jobs from DB", count)
        return count

    async def retry_failed_jobs(self, session_factory: Callable | None = None) -> int:
        """Re-enqueue all jobs currently in FAILED status that can be retried.

        Opens its own session to query failed jobs and re-enqueue those with
        remaining retry budget.  Returns the number of jobs re-queued.

        Args:
            session_factory: Override the session factory (useful in tests).

        Returns:
            Count of job IDs pushed back onto the queue.
        """
        factory = session_factory or self._session_factory
        from app.constants import JobStatus
        from app.registry import create_registry

        count = 0
        async with factory() as session:
            try:
                registry = create_registry(session)
                svc = registry.job_service
                failed_jobs = await svc.list_by_status(JobStatus.FAILED)
                for job in failed_jobs:
                    if svc.can_retry(job):
                        await svc.retry_job(job.id)
                        await self._dispatcher.enqueue(job.id)
                        count += 1
                await session.commit()
            except Exception:
                await session.rollback()
                raise

        if count:
            logger.info("WorkerManager re-enqueued {} failed jobs", count)
        return count
