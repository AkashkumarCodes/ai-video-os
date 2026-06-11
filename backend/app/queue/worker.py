"""Async worker — processes one job at a time from the dispatcher."""

import asyncio
from collections.abc import Callable
from contextlib import asynccontextmanager
from typing import Any

from loguru import logger
from sqlalchemy.ext.asyncio import AsyncSession

from app.constants import JobLogLevel, JobType
from app.queue.dispatcher import Dispatcher
from app.registry import create_registry


# ── Handlers ──────────────────────────────────────────────────────────────────

async def _placeholder(job_type: str, payload: dict | None) -> dict:
    await asyncio.sleep(0)
    return {"status": "placeholder", "job_type": job_type}


async def _analyze_channel(job_type: str, payload: dict | None, session_factory: Callable) -> dict:
    channel_id: str | None = (payload or {}).get("channel_id")
    url: str | None = (payload or {}).get("url")
    max_videos: int = int((payload or {}).get("max_videos", 10))
    video_selection: str = str((payload or {}).get("video_selection", "latest"))
    content_type: str = str((payload or {}).get("content_type", "videos"))

    if channel_id is None or url is None:
        await asyncio.sleep(0)
        return {"status": "failed", "job_type": job_type, "note": "missing channel_id or url in payload"}

    async with _session(session_factory) as session:
        registry = create_registry(session)
        result = await registry.youtube_collector.analyze_channel(
            channel_id, url,
            max_videos=max_videos,
            video_selection=video_selection,
            content_type=content_type,
        )
    return result


async def _transcribe_video(job_type: str, payload: dict | None, session_factory: Callable) -> dict:
    video_id: str | None = (payload or {}).get("video_id")
    url: str | None = (payload or {}).get("url")

    if video_id is None or url is None:
        await asyncio.sleep(0)
        return {"status": "failed", "job_type": job_type, "note": "missing video_id or url in payload"}

    async with _session(session_factory) as session:
        registry = create_registry(session)
        segments = await registry.video_analysis.extract_transcript(
            video_id, None  # type: ignore[arg-type]
        )
    return {"video_id": video_id, "segments": len(segments)}


async def _detect_scenes(job_type: str, payload: dict | None, session_factory: Callable) -> dict:
    video_id: str | None = (payload or {}).get("video_id")
    url: str | None = (payload or {}).get("url")

    if video_id is None or url is None:
        await asyncio.sleep(0)
        return {"status": "failed", "job_type": job_type, "note": "missing video_id or url in payload"}

    async with _session(session_factory) as session:
        registry = create_registry(session)
        scenes = await registry.video_analysis.detect_scenes(
            video_id, None  # type: ignore[arg-type]
        )
    return {"video_id": video_id, "scenes": len(scenes)}


async def _extract_events(job_type: str, payload: dict | None, session_factory: Callable) -> dict:
    video_id: str | None = (payload or {}).get("video_id")
    url: str | None = (payload or {}).get("url")

    if video_id is None or url is None:
        await asyncio.sleep(0)
        return {"status": "failed", "job_type": job_type, "note": "missing video_id or url in payload"}

    async with _session(session_factory) as session:
        registry = create_registry(session)
        result = await registry.video_analysis.analyse_video(video_id, url)
    return result


_VIDEO_JOB_TYPES = {
    str(JobType.TRANSCRIBE_VIDEO),
    str(JobType.DETECT_SCENES),
    str(JobType.EXTRACT_EVENTS),
}

_HANDLER_MAP: dict[str, Callable[..., Any]] = {
    str(JobType.ANALYZE_CHANNEL):    _analyze_channel,
    str(JobType.TRANSCRIBE_VIDEO):   _transcribe_video,
    str(JobType.DETECT_SCENES):      _detect_scenes,
    str(JobType.EXTRACT_EVENTS):     _extract_events,
    str(JobType.ANALYZE_GAMEPLAY):   _placeholder,
    str(JobType.BUILD_CREATOR_DNA):  _placeholder,
    str(JobType.GENERATE_IDEAS):     _placeholder,
    str(JobType.GENERATE_BLUEPRINT): _placeholder,
    str(JobType.RENDER_VIDEO):       _placeholder,
}

_SESSION_FACTORY_TYPES = {
    str(JobType.ANALYZE_CHANNEL),
    str(JobType.TRANSCRIBE_VIDEO),
    str(JobType.DETECT_SCENES),
    str(JobType.EXTRACT_EVENTS),
}


# ── Session helper ────────────────────────────────────────────────────────────

@asynccontextmanager
async def _session(session_factory: Callable):
    async with session_factory() as s:
        try:
            yield s
            await s.commit()
        except Exception:
            await s.rollback()
            raise


# ── Core job processor ────────────────────────────────────────────────────────

async def _record_failure(job_id: str, error_msg: str, session_factory: Callable) -> None:
    """Write mark_failed + error log using a fresh session. Never raises."""
    try:
        async with _session(session_factory) as s:
            svc = create_registry(s).job_service
            await svc.mark_failed(job_id, error_msg)
            await svc.log(job_id, JobLogLevel.ERROR, error_msg)
    except Exception:
        logger.exception("Worker: could not record failure for job_id={}", job_id)


async def process_job(job_id: str, session_factory: Callable) -> None:
    # ── 1. Fetch job metadata (short session, commits immediately) ─────────────
    async with _session(session_factory) as session:
        svc = create_registry(session).job_service
        job = await svc.get(job_id)
        if job is None:
            logger.warning("Worker: unknown job_id={} — skipping", job_id)
            return
        job_type = str(job.type)
        payload = job.payload
        handler = _HANDLER_MAP.get(job_type)

    # ── 2. Mark running (short session, commits before handler starts) ─────────
    try:
        async with _session(session_factory) as session:
            svc = create_registry(session).job_service
            await svc.mark_running(job_id)
            await svc.log(job_id, JobLogLevel.INFO, f"Starting {job_type}")
    except Exception as exc:
        error_msg = str(exc) or repr(exc)
        logger.error("Job {} ({}) failed to mark running: {}", job_id, job_type, error_msg)
        await _record_failure(job_id, error_msg, session_factory)
        return

    # ── 3. Execute handler (no session held open across external I/O) ──────────
    try:
        if handler is not None:
            if job_type in _SESSION_FACTORY_TYPES:
                result = await handler(job_type, payload, session_factory)
            else:
                result = await handler(job_type, payload)
        else:
            result = {"status": "placeholder", "job_type": job_type, "note": "no handler registered"}

        # ── 4. Mark completed (fresh short session) ────────────────────────────
        async with _session(session_factory) as session:
            svc = create_registry(session).job_service
            await svc.mark_completed(job_id, result=result)
            await svc.log(job_id, JobLogLevel.INFO, "Completed")
        logger.info("Job {} ({}) completed", job_id, job_type)

    except Exception as exc:
        error_msg = str(exc) or repr(exc)
        logger.error("Job {} ({}) failed: {}", job_id, job_type, error_msg)
        await _record_failure(job_id, error_msg, session_factory)


# ── Worker loop ───────────────────────────────────────────────────────────────

async def worker_loop(
    dispatcher: Dispatcher,
    worker_id: int,
    session_factory: Callable,
) -> None:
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
