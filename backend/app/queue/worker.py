"""Async worker — processes one job at a time from the dispatcher.

Each job gets its own database session to avoid cross-job state bleed.
Handlers are placeholders; real implementations will be wired in later
phases when yt-dlp / FFmpeg / Claude are introduced.
"""

import asyncio
from collections.abc import Callable
from contextlib import asynccontextmanager
from typing import Any

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import JobLogLevel, JobType
from app.queue.dispatcher import Dispatcher
from app.registry import create_registry


# ── Placeholder handlers ──────────────────────────────────────────────────────
# Maps job type → coroutine that accepts a payload dict and returns a result.
# Replace each stub with the real implementation in a future phase.

async def _placeholder(job_type: str, payload: dict | None) -> dict:
    """Generic placeholder: yields to the event loop and returns a stub result."""
    await asyncio.sleep(0)
    return {"status": "placeholder", "job_type": job_type}


_HANDLER_MAP: dict[str, Callable[..., Any]] = {
    str(JobType.ANALYZE_CHANNEL):    _placeholder,
    str(JobType.ANALYZE_GAMEPLAY):   _placeholder,
    str(JobType.BUILD_CREATOR_DNA):  _placeholder,
    str(JobType.GENERATE_IDEAS):     _placeholder,
    str(JobType.GENERATE_BLUEPRINT): _placeholder,
    str(JobType.RENDER_VIDEO):       _placeholder,
}


# ── Session helper ────────────────────────────────────────────────────────────

@asynccontextmanager
async def _session(session_factory: Callable):
    """Open a session, commit on clean exit, rollback on error."""
    async with session_factory() as s:
        try:
            yield s
            await s.commit()
        except Exception:
            await s.rollback()
            raise


# ── Core job processor ────────────────────────────────────────────────────────

async def process_job(job_id: str, session_factory: Callable) -> None:
    """Drive a single job through its full lifecycle.

    Opens a dedicated session, transitions the job through
    PENDING → RUNNING → COMPLETED (or FAILED), logs each step,
    and commits atomically.

    Args:
        job_id: UUID of the job to execute.
        session_factory: Callable returning an async session context manager.
    """
    async with _session(session_factory) as session:
        registry = create_registry(session)
        svc = registry.job_service

        job = await svc.get(job_id)
        if job is None:
            logger.warning("Worker: unknown job_id={} — skipping", job_id)
            return

        job_type = str(job.type)
        handler = _HANDLER_MAP.get(job_type)

        try:
            await svc.mark_running(job_id)
            await svc.log(job_id, JobLogLevel.INFO, f"Starting {job_type}")

            if handler is not None:
                result = await handler(job_type, job.payload)
            else:
                result = {"status": "placeholder", "job_type": job_type, "note": "no handler registered"}

            await svc.mark_completed(job_id, result=result)
            await svc.log(job_id, JobLogLevel.INFO, "Completed")
            logger.info("Job {} ({}) completed", job_id, job_type)

        except Exception as exc:
            error_msg = str(exc) or repr(exc)
            logger.error("Job {} ({}) failed: {}", job_id, job_type, error_msg)

            # Best-effort: record the failure; if this also throws we let the
            # outer _session rollback clean up.
            await svc.mark_failed(job_id, error_msg)
            await svc.log(job_id, JobLogLevel.ERROR, error_msg)


# ── Worker loop ───────────────────────────────────────────────────────────────

async def worker_loop(
    dispatcher: Dispatcher,
    worker_id: int,
    session_factory: Callable,
) -> None:
    """Continuously pull jobs from the dispatcher and process them.

    Runs until cancelled (graceful shutdown via WorkerManager.stop()).

    Args:
        dispatcher: Dispatcher to pull job IDs from.
        worker_id: Integer label used in log messages.
        session_factory: Passed through to process_job for each job.
    """
    logger.info("Worker-{} started", worker_id)
    try:
        while True:
            job_id = await dispatcher.dequeue()
            logger.debug("Worker-{} dequeued job_id={}", worker_id, job_id)
            try:
                await process_job(job_id, session_factory)
            except Exception:
                logger.exception(
                    "Worker-{} unhandled error processing job_id={}", worker_id, job_id
                )
            finally:
                dispatcher.task_done()
    except asyncio.CancelledError:
        logger.info("Worker-{} shutting down", worker_id)
        raise
