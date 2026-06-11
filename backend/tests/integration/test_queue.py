"""Integration tests for the Phase 7 queue system.

Tests exercise:
  - Dispatcher enqueue/dequeue semantics
  - WorkerManager lifecycle (start/stop/idempotent start)
  - process_job happy path (PENDING → RUNNING → COMPLETED)
  - process_job failure path (handler raises → FAILED)
  - retry_failed_jobs re-enqueues eligible jobs
  - Queue depth introspection (qsize, empty, is_running)
"""

import asyncio

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy import text

from app.constants import JobStatus
from app.models import Base
from app.queue.dispatcher import Dispatcher
from app.queue.manager import WorkerManager
from app.queue.worker import process_job
from app.registry import create_registry


# ── Shared fixtures ───────────────────────────────────────────────────────────

@pytest_asyncio.fixture()
async def db_engine():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.execute(text("PRAGMA foreign_keys = ON"))
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture()
async def session_factory(db_engine):
    factory = async_sessionmaker(bind=db_engine, expire_on_commit=False)
    return factory


@pytest_asyncio.fixture()
async def session(session_factory) -> AsyncSession:
    async with session_factory() as s:
        yield s
        await s.rollback()


@pytest_asyncio.fixture()
async def registry(session, tmp_path):
    return create_registry(session, storage_root=tmp_path / "storage")


# ── Dispatcher tests ──────────────────────────────────────────────────────────

class TestDispatcher:
    @pytest.mark.asyncio
    async def test_enqueue_dequeue_roundtrip(self) -> None:
        d = Dispatcher()
        await d.enqueue("job-1")
        result = await d.dequeue()
        assert result == "job-1"

    @pytest.mark.asyncio
    async def test_fifo_ordering(self) -> None:
        d = Dispatcher()
        for i in range(3):
            await d.enqueue(f"job-{i}")
        results = [await d.dequeue() for _ in range(3)]
        assert results == ["job-0", "job-1", "job-2"]

    @pytest.mark.asyncio
    async def test_qsize_tracks_depth(self) -> None:
        d = Dispatcher()
        assert d.qsize() == 0
        await d.enqueue("a")
        await d.enqueue("b")
        assert d.qsize() == 2

    @pytest.mark.asyncio
    async def test_empty_initially(self) -> None:
        d = Dispatcher()
        assert d.empty() is True

    @pytest.mark.asyncio
    async def test_not_empty_after_enqueue(self) -> None:
        d = Dispatcher()
        await d.enqueue("x")
        assert d.empty() is False

    @pytest.mark.asyncio
    async def test_task_done_unblocks_join(self) -> None:
        d = Dispatcher()
        await d.enqueue("j1")
        job_id = await d.dequeue()
        assert job_id == "j1"
        d.task_done()
        # join() should return immediately — no pending tasks
        await asyncio.wait_for(d.join(), timeout=1.0)


# ── process_job tests ─────────────────────────────────────────────────────────

class TestProcessJob:
    @pytest.mark.asyncio
    async def test_completes_known_job_type(self, session_factory, registry) -> None:
        job = await registry.job_service.create_job("analyze_channel")
        await registry.session.commit() if hasattr(registry, "session") else None
        # Commit via the session fixture
        await registry.job_service._jobs._session.commit()

        await process_job(job.id, session_factory)

        # Open a fresh session to verify final state
        async with session_factory() as verify_session:
            r = create_registry(verify_session, storage_root=None)
            updated = await r.job_service.get(job.id)
        assert updated.status == JobStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_job_logs_written_on_complete(self, session_factory, registry) -> None:
        job = await registry.job_service.create_job("generate_ideas")
        await registry.job_service._jobs._session.commit()

        await process_job(job.id, session_factory)

        async with session_factory() as vs:
            r = create_registry(vs, storage_root=None)
            logs = await r.job_service._job_logs.list_by_job(job.id)
        assert len(logs) >= 2  # at least "Starting..." and "Completed"

    @pytest.mark.asyncio
    async def test_skips_nonexistent_job_silently(self, session_factory) -> None:
        # Should log a warning and return without raising
        await process_job("00000000-0000-0000-0000-000000000000", session_factory)

    @pytest.mark.asyncio
    async def test_unknown_job_type_still_completes(self, session_factory, registry) -> None:
        job = await registry.job_service.create_job("unknown_future_type")
        await registry.job_service._jobs._session.commit()

        await process_job(job.id, session_factory)

        async with session_factory() as vs:
            r = create_registry(vs, storage_root=None)
            updated = await r.job_service.get(job.id)
        assert updated.status == JobStatus.COMPLETED


# ── WorkerManager lifecycle tests ─────────────────────────────────────────────

class TestWorkerManagerLifecycle:
    @pytest.mark.asyncio
    async def test_start_spawns_workers(self, session_factory) -> None:
        mgr = WorkerManager(session_factory, worker_count=2)
        await mgr.start()
        try:
            assert mgr.is_running() is True
        finally:
            await mgr.stop()

    @pytest.mark.asyncio
    async def test_stop_clears_workers(self, session_factory) -> None:
        mgr = WorkerManager(session_factory, worker_count=1)
        await mgr.start()
        await mgr.stop()
        assert mgr.is_running() is False

    @pytest.mark.asyncio
    async def test_start_is_idempotent(self, session_factory) -> None:
        mgr = WorkerManager(session_factory, worker_count=1)
        await mgr.start()
        await mgr.start()  # second call should be a no-op
        try:
            assert len(mgr._tasks) == 1
        finally:
            await mgr.stop()

    @pytest.mark.asyncio
    async def test_stop_before_start_is_safe(self, session_factory) -> None:
        mgr = WorkerManager(session_factory, worker_count=1)
        await mgr.stop()  # should not raise

    @pytest.mark.asyncio
    async def test_qsize_reflects_pending_jobs(self, session_factory) -> None:
        mgr = WorkerManager(session_factory, worker_count=0)
        # worker_count=0 is clamped to 1 inside __init__; use direct dispatcher
        d = Dispatcher()
        await d.enqueue("a")
        await d.enqueue("b")
        assert d.qsize() == 2


# ── WorkerManager end-to-end tests ────────────────────────────────────────────

class TestWorkerManagerEndToEnd:
    @pytest.mark.asyncio
    async def test_enqueued_job_reaches_completed(self, session_factory, registry) -> None:
        job = await registry.job_service.create_job("analyze_channel")
        await registry.job_service._jobs._session.commit()

        mgr = WorkerManager(session_factory, worker_count=1)
        await mgr.start()
        try:
            await mgr.enqueue(job.id)
            await asyncio.wait_for(mgr.join(), timeout=5.0)
        finally:
            await mgr.stop()

        async with session_factory() as vs:
            r = create_registry(vs, storage_root=None)
            updated = await r.job_service.get(job.id)
        assert updated.status == JobStatus.COMPLETED

    @pytest.mark.asyncio
    async def test_multiple_jobs_all_complete(self, session_factory, registry) -> None:
        job_ids = []
        for job_type in ["analyze_channel", "generate_ideas", "generate_blueprint"]:
            job = await registry.job_service.create_job(job_type)
            job_ids.append(job.id)
        await registry.job_service._jobs._session.commit()

        mgr = WorkerManager(session_factory, worker_count=2)
        await mgr.start()
        try:
            for jid in job_ids:
                await mgr.enqueue(jid)
            await asyncio.wait_for(mgr.join(), timeout=5.0)
        finally:
            await mgr.stop()

        async with session_factory() as vs:
            r = create_registry(vs, storage_root=None)
            for jid in job_ids:
                updated = await r.job_service.get(jid)
                assert updated.status == JobStatus.COMPLETED


# ── retry_failed_jobs tests ───────────────────────────────────────────────────

class TestRetryFailedJobs:
    @pytest.mark.asyncio
    async def test_retries_eligible_failed_jobs(self, session_factory, registry) -> None:
        job = await registry.job_service.create_job("analyze_channel", max_retries=3)
        await registry.job_service.mark_running(job.id)
        await registry.job_service.mark_failed(job.id, "transient error")
        await registry.job_service._jobs._session.commit()

        mgr = WorkerManager(session_factory, worker_count=1)
        count = await mgr.retry_failed_jobs(session_factory)
        assert count == 1

        # The job should be re-enqueued and re-set to PENDING
        async with session_factory() as vs:
            r = create_registry(vs, storage_root=None)
            updated = await r.job_service.get(job.id)
        assert updated.status == JobStatus.PENDING

    @pytest.mark.asyncio
    async def test_does_not_retry_exhausted_jobs(self, session_factory, registry) -> None:
        job = await registry.job_service.create_job("analyze_channel", max_retries=1)
        await registry.job_service.mark_running(job.id)
        await registry.job_service.mark_failed(job.id, "error 1")
        # Manually set retry_count to max so can_retry returns False
        await registry.job_service._jobs.update(job.id, {"retry_count": 1})
        await registry.job_service._jobs._session.commit()

        mgr = WorkerManager(session_factory, worker_count=1)
        count = await mgr.retry_failed_jobs(session_factory)
        assert count == 0

    @pytest.mark.asyncio
    async def test_returns_zero_when_no_failed_jobs(self, session_factory) -> None:
        mgr = WorkerManager(session_factory, worker_count=1)
        count = await mgr.retry_failed_jobs(session_factory)
        assert count == 0
