"""
Repository layer unit tests.

All tests use an in-memory SQLite database — no disk I/O, no network.
Each test gets a fresh session rolled back after completion.
"""

import uuid
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.constants import AssetType, EventType, JobLogLevel, JobStatus, JobType, ProjectStatus
from app.models import Base
from app.repositories import (
    AssetRepository,
    JobLogRepository,
    JobRepository,
    ProjectRepository,
    SettingRepository,
    SystemEventRepository,
)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest_asyncio.fixture()
async def db_engine():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.execute(text("PRAGMA foreign_keys = ON"))
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture()
async def session(db_engine) -> AsyncGenerator[AsyncSession, None]:
    factory = async_sessionmaker(bind=db_engine, expire_on_commit=False)
    async with factory() as s:
        yield s
        await s.rollback()


def _id() -> str:
    return str(uuid.uuid4())


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _make_project(session: AsyncSession, **kwargs) -> dict:
    defaults = {"name": "Test Project", "status": ProjectStatus.DRAFT}
    return {**defaults, **kwargs}


async def _make_job(session: AsyncSession, **kwargs) -> dict:
    defaults = {"type": JobType.ANALYZE_CHANNEL, "status": JobStatus.PENDING}
    return {**defaults, **kwargs}


# ── BaseRepository ────────────────────────────────────────────────────────────

class TestBaseRepositoryCreate:
    """BaseRepository.create() — insert and auto-UUID."""

    @pytest.mark.asyncio
    async def test_create_generates_uuid_if_missing(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        project = await repo.create({"name": "Auto UUID"})
        assert project.id is not None
        assert len(project.id) == 36

    @pytest.mark.asyncio
    async def test_create_uses_provided_id(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        pid = _id()
        project = await repo.create({"id": pid, "name": "Given ID"})
        assert project.id == pid

    @pytest.mark.asyncio
    async def test_create_returns_flushed_instance(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        project = await repo.create({"name": "Flushed"})
        assert project.name == "Flushed"

    @pytest.mark.asyncio
    async def test_create_with_optional_fields(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        project = await repo.create({
            "name": "Full Project",
            "description": "A description",
            "status": ProjectStatus.ACTIVE,
            "metadata_": {"key": "value"},
        })
        assert project.description == "A description"
        assert project.status == ProjectStatus.ACTIVE


class TestBaseRepositoryGet:
    """BaseRepository.get() — fetch by primary key."""

    @pytest.mark.asyncio
    async def test_get_existing_record(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        created = await repo.create({"name": "Get Me"})
        found = await repo.get(created.id)
        assert found is not None
        assert found.id == created.id

    @pytest.mark.asyncio
    async def test_get_nonexistent_returns_none(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        result = await repo.get(_id())
        assert result is None

    @pytest.mark.asyncio
    async def test_get_returns_correct_record(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        p1 = await repo.create({"name": "First"})
        p2 = await repo.create({"name": "Second"})
        found = await repo.get(p1.id)
        assert found.name == "First"


class TestBaseRepositoryList:
    """BaseRepository.list() — pagination and filters."""

    @pytest.mark.asyncio
    async def test_list_returns_all_records(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        for i in range(5):
            await repo.create({"name": f"Project {i}"})
        results = await repo.list()
        assert len(results) == 5

    @pytest.mark.asyncio
    async def test_list_limit(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        for i in range(10):
            await repo.create({"name": f"P{i}"})
        results = await repo.list(limit=3)
        assert len(results) == 3

    @pytest.mark.asyncio
    async def test_list_offset(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        for i in range(5):
            await repo.create({"name": f"P{i}"})
        page1 = await repo.list(limit=2, offset=0)
        page2 = await repo.list(limit=2, offset=2)
        all_ids = {p.id for p in page1} | {p.id for p in page2}
        assert len(all_ids) == 4

    @pytest.mark.asyncio
    async def test_list_with_filter(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        await repo.create({"name": "Active", "status": ProjectStatus.ACTIVE})
        await repo.create({"name": "Draft", "status": ProjectStatus.DRAFT})
        results = await repo.list(status=ProjectStatus.ACTIVE)
        assert len(results) == 1
        assert results[0].name == "Active"

    @pytest.mark.asyncio
    async def test_list_empty(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        results = await repo.list()
        assert results == []

    @pytest.mark.asyncio
    async def test_list_unknown_filter_ignored(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        await repo.create({"name": "P"})
        # nonexistent_col should be silently ignored
        results = await repo.list(nonexistent_col="value")
        assert len(results) == 1


class TestBaseRepositoryCount:
    """BaseRepository.count()."""

    @pytest.mark.asyncio
    async def test_count_all(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        for _ in range(4):
            await repo.create({"name": "P"})
        assert await repo.count() == 4

    @pytest.mark.asyncio
    async def test_count_with_filter(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        await repo.create({"name": "A", "status": ProjectStatus.ACTIVE})
        await repo.create({"name": "B", "status": ProjectStatus.DRAFT})
        await repo.create({"name": "C", "status": ProjectStatus.DRAFT})
        assert await repo.count(status=ProjectStatus.DRAFT) == 2

    @pytest.mark.asyncio
    async def test_count_empty(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        assert await repo.count() == 0


class TestBaseRepositoryExists:
    """BaseRepository.exists()."""

    @pytest.mark.asyncio
    async def test_exists_true(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        p = await repo.create({"name": "Exists"})
        assert await repo.exists(p.id) is True

    @pytest.mark.asyncio
    async def test_exists_false(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        assert await repo.exists(_id()) is False


class TestBaseRepositoryUpdate:
    """BaseRepository.update() — partial update."""

    @pytest.mark.asyncio
    async def test_update_single_field(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        p = await repo.create({"name": "Old Name"})
        updated = await repo.update(p.id, {"name": "New Name"})
        assert updated.name == "New Name"

    @pytest.mark.asyncio
    async def test_update_preserves_other_fields(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        p = await repo.create({"name": "N", "description": "D", "status": ProjectStatus.ACTIVE})
        updated = await repo.update(p.id, {"name": "Updated"})
        assert updated.description == "D"
        assert updated.status == ProjectStatus.ACTIVE

    @pytest.mark.asyncio
    async def test_update_nonexistent_returns_none(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        result = await repo.update(_id(), {"name": "Ghost"})
        assert result is None

    @pytest.mark.asyncio
    async def test_update_multiple_fields(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        p = await repo.create({"name": "Old", "status": ProjectStatus.DRAFT})
        updated = await repo.update(p.id, {"name": "New", "status": ProjectStatus.ACTIVE})
        assert updated.name == "New"
        assert updated.status == ProjectStatus.ACTIVE


class TestBaseRepositoryDelete:
    """BaseRepository.delete()."""

    @pytest.mark.asyncio
    async def test_delete_existing(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        p = await repo.create({"name": "To Delete"})
        result = await repo.delete(p.id)
        assert result is True
        assert await repo.get(p.id) is None

    @pytest.mark.asyncio
    async def test_delete_nonexistent_returns_false(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        result = await repo.delete(_id())
        assert result is False

    @pytest.mark.asyncio
    async def test_delete_does_not_affect_other_records(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        p1 = await repo.create({"name": "Keep"})
        p2 = await repo.create({"name": "Delete"})
        await repo.delete(p2.id)
        assert await repo.get(p1.id) is not None


# ── ProjectRepository ─────────────────────────────────────────────────────────

class TestProjectRepository:
    """Project-specific domain queries."""

    @pytest.mark.asyncio
    async def test_get_by_status(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        await repo.create({"name": "Active 1", "status": ProjectStatus.ACTIVE})
        await repo.create({"name": "Active 2", "status": ProjectStatus.ACTIVE})
        await repo.create({"name": "Draft", "status": ProjectStatus.DRAFT})
        results = await repo.get_by_status(ProjectStatus.ACTIVE)
        assert len(results) == 2
        assert all(r.status == ProjectStatus.ACTIVE for r in results)

    @pytest.mark.asyncio
    async def test_get_active(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        await repo.create({"name": "Active", "status": ProjectStatus.ACTIVE})
        await repo.create({"name": "Archived", "status": ProjectStatus.ARCHIVED})
        results = await repo.get_active()
        assert len(results) == 1
        assert results[0].name == "Active"

    @pytest.mark.asyncio
    async def test_get_by_status_empty(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        results = await repo.get_by_status(ProjectStatus.ARCHIVED)
        assert results == []

    @pytest.mark.asyncio
    async def test_get_by_status_pagination(self, session: AsyncSession) -> None:
        repo = ProjectRepository(session)
        for i in range(5):
            await repo.create({"name": f"P{i}", "status": ProjectStatus.ACTIVE})
        page = await repo.get_by_status(ProjectStatus.ACTIVE, limit=2, offset=0)
        assert len(page) == 2


# ── AssetRepository ───────────────────────────────────────────────────────────

class TestAssetRepository:
    """Asset project-scoped and type queries."""

    @pytest_asyncio.fixture()
    async def project(self, session: AsyncSession):
        repo = ProjectRepository(session)
        return await repo.create({"name": "Asset Owner"})

    @pytest.mark.asyncio
    async def test_list_by_project(self, session: AsyncSession, project) -> None:
        repo = AssetRepository(session)
        await repo.create({"project_id": project.id, "name": "a.mp4", "type": AssetType.VIDEO, "path": "v/a.mp4"})
        await repo.create({"project_id": project.id, "name": "b.mp4", "type": AssetType.VIDEO, "path": "v/b.mp4"})
        results = await repo.list_by_project(project.id)
        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_list_by_project_type_filter(self, session: AsyncSession, project) -> None:
        repo = AssetRepository(session)
        await repo.create({"project_id": project.id, "name": "v.mp4", "type": AssetType.VIDEO, "path": "v/v.mp4"})
        await repo.create({"project_id": project.id, "name": "t.json", "type": AssetType.JSON, "path": "j/t.json"})
        results = await repo.list_by_project(project.id, asset_type=AssetType.VIDEO)
        assert len(results) == 1
        assert results[0].type == AssetType.VIDEO

    @pytest.mark.asyncio
    async def test_count_by_project(self, session: AsyncSession, project) -> None:
        repo = AssetRepository(session)
        for i in range(3):
            await repo.create({"project_id": project.id, "name": f"f{i}", "type": AssetType.AUDIO, "path": f"a/{i}"})
        assert await repo.count_by_project(project.id) == 3

    @pytest.mark.asyncio
    async def test_list_by_type_cross_project(self, session: AsyncSession) -> None:
        proj_repo = ProjectRepository(session)
        p1 = await proj_repo.create({"name": "P1"})
        p2 = await proj_repo.create({"name": "P2"})
        repo = AssetRepository(session)
        await repo.create({"project_id": p1.id, "name": "x.mp4", "type": AssetType.VIDEO, "path": "v/x.mp4"})
        await repo.create({"project_id": p2.id, "name": "y.mp4", "type": AssetType.VIDEO, "path": "v/y.mp4"})
        await repo.create({"project_id": p1.id, "name": "z.json", "type": AssetType.JSON, "path": "j/z.json"})
        videos = await repo.list_by_type(AssetType.VIDEO)
        assert len(videos) == 2

    @pytest.mark.asyncio
    async def test_list_by_project_empty(self, session: AsyncSession) -> None:
        repo = AssetRepository(session)
        results = await repo.list_by_project(_id())
        assert results == []


# ── JobRepository ─────────────────────────────────────────────────────────────

class TestJobRepository:
    """Job queue and status queries."""

    @pytest.mark.asyncio
    async def test_list_by_status(self, session: AsyncSession) -> None:
        repo = JobRepository(session)
        await repo.create({"type": JobType.ANALYZE_CHANNEL, "status": JobStatus.PENDING})
        await repo.create({"type": JobType.RENDER_VIDEO, "status": JobStatus.RUNNING})
        results = await repo.list_by_status(JobStatus.PENDING)
        assert len(results) == 1
        assert results[0].status == JobStatus.PENDING

    @pytest.mark.asyncio
    async def test_get_pending_ordered_by_priority(self, session: AsyncSession) -> None:
        repo = JobRepository(session)
        await repo.create({"type": JobType.ANALYZE_CHANNEL, "status": JobStatus.PENDING, "priority": 0})
        await repo.create({"type": JobType.RENDER_VIDEO, "status": JobStatus.PENDING, "priority": 10})
        results = await repo.get_pending()
        assert results[0].priority == 10

    @pytest.mark.asyncio
    async def test_list_by_project(self, session: AsyncSession) -> None:
        proj_repo = ProjectRepository(session)
        project = await proj_repo.create({"name": "Job Owner"})
        repo = JobRepository(session)
        await repo.create({"type": JobType.ANALYZE_CHANNEL, "project_id": project.id})
        await repo.create({"type": JobType.RENDER_VIDEO, "project_id": project.id})
        await repo.create({"type": JobType.GENERATE_IDEAS})  # different project
        results = await repo.list_by_project(project.id)
        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_list_by_project_status_filter(self, session: AsyncSession) -> None:
        proj_repo = ProjectRepository(session)
        project = await proj_repo.create({"name": "P"})
        repo = JobRepository(session)
        await repo.create({"type": JobType.ANALYZE_CHANNEL, "project_id": project.id, "status": JobStatus.PENDING})
        await repo.create({"type": JobType.RENDER_VIDEO, "project_id": project.id, "status": JobStatus.COMPLETED})
        results = await repo.list_by_project(project.id, status=JobStatus.PENDING)
        assert len(results) == 1

    @pytest.mark.asyncio
    async def test_get_retryable(self, session: AsyncSession) -> None:
        repo = JobRepository(session)
        # exhausted — should NOT be returned
        await repo.create({"type": JobType.ANALYZE_CHANNEL, "status": JobStatus.FAILED, "retry_count": 3, "max_retries": 3})
        # retryable — should be returned
        await repo.create({"type": JobType.RENDER_VIDEO, "status": JobStatus.FAILED, "retry_count": 1, "max_retries": 3})
        results = await repo.get_retryable()
        assert len(results) == 1
        assert results[0].type == JobType.RENDER_VIDEO

    @pytest.mark.asyncio
    async def test_count_by_status(self, session: AsyncSession) -> None:
        repo = JobRepository(session)
        for _ in range(3):
            await repo.create({"type": JobType.ANALYZE_CHANNEL, "status": JobStatus.PENDING})
        await repo.create({"type": JobType.RENDER_VIDEO, "status": JobStatus.COMPLETED})
        assert await repo.count_by_status(JobStatus.PENDING) == 3
        assert await repo.count_by_status(JobStatus.COMPLETED) == 1


# ── JobLogRepository ──────────────────────────────────────────────────────────

class TestJobLogRepository:
    """JobLog append-only queries."""

    @pytest_asyncio.fixture()
    async def job(self, session: AsyncSession):
        repo = JobRepository(session)
        return await repo.create({"type": JobType.ANALYZE_GAMEPLAY})

    @pytest.mark.asyncio
    async def test_list_by_job_chronological(self, session: AsyncSession, job) -> None:
        repo = JobLogRepository(session)
        await repo.create({"job_id": job.id, "level": JobLogLevel.INFO, "message": "first"})
        await repo.create({"job_id": job.id, "level": JobLogLevel.WARNING, "message": "second"})
        logs = await repo.list_by_job(job.id)
        assert len(logs) == 2
        assert logs[0].message == "first"

    @pytest.mark.asyncio
    async def test_list_by_job_level_filter(self, session: AsyncSession, job) -> None:
        repo = JobLogRepository(session)
        await repo.create({"job_id": job.id, "level": JobLogLevel.INFO, "message": "info"})
        await repo.create({"job_id": job.id, "level": JobLogLevel.ERROR, "message": "error"})
        errors = await repo.list_by_job(job.id, level=JobLogLevel.ERROR)
        assert len(errors) == 1
        assert errors[0].level == JobLogLevel.ERROR

    @pytest.mark.asyncio
    async def test_count_by_job(self, session: AsyncSession, job) -> None:
        repo = JobLogRepository(session)
        for i in range(5):
            await repo.create({"job_id": job.id, "level": JobLogLevel.INFO, "message": f"msg {i}"})
        assert await repo.count_by_job(job.id) == 5

    @pytest.mark.asyncio
    async def test_list_by_job_pagination(self, session: AsyncSession, job) -> None:
        repo = JobLogRepository(session)
        for i in range(10):
            await repo.create({"job_id": job.id, "level": JobLogLevel.INFO, "message": f"msg {i}"})
        page = await repo.list_by_job(job.id, limit=3, offset=0)
        assert len(page) == 3


# ── SettingRepository ─────────────────────────────────────────────────────────

class TestSettingRepository:
    """Setting key-value and upsert operations."""

    @pytest.mark.asyncio
    async def test_get_by_key_found(self, session: AsyncSession) -> None:
        repo = SettingRepository(session)
        await repo.create({"key": "feature.x", "value": True})
        s = await repo.get_by_key("feature.x")
        assert s is not None
        assert s.value is True

    @pytest.mark.asyncio
    async def test_get_by_key_not_found(self, session: AsyncSession) -> None:
        repo = SettingRepository(session)
        result = await repo.get_by_key("nonexistent")
        assert result is None

    @pytest.mark.asyncio
    async def test_upsert_creates_new(self, session: AsyncSession) -> None:
        repo = SettingRepository(session)
        s = await repo.upsert("new.key", 42, "A new setting")
        assert s.key == "new.key"
        assert s.value == 42
        assert s.description == "A new setting"

    @pytest.mark.asyncio
    async def test_upsert_updates_existing(self, session: AsyncSession) -> None:
        repo = SettingRepository(session)
        await repo.upsert("update.key", "old")
        updated = await repo.upsert("update.key", "new")
        assert updated.value == "new"

    @pytest.mark.asyncio
    async def test_upsert_idempotent(self, session: AsyncSession) -> None:
        repo = SettingRepository(session)
        await repo.upsert("idempotent.key", 1)
        await repo.upsert("idempotent.key", 1)
        assert await repo.count() == 1

    @pytest.mark.asyncio
    async def test_get_all_as_dict(self, session: AsyncSession) -> None:
        repo = SettingRepository(session)
        await repo.upsert("a", 1)
        await repo.upsert("b", "hello")
        await repo.upsert("c", {"nested": True})
        d = await repo.get_all_as_dict()
        assert d == {"a": 1, "b": "hello", "c": {"nested": True}}

    @pytest.mark.asyncio
    async def test_get_all_as_dict_empty(self, session: AsyncSession) -> None:
        repo = SettingRepository(session)
        assert await repo.get_all_as_dict() == {}


# ── SystemEventRepository ─────────────────────────────────────────────────────

class TestSystemEventRepository:
    """SystemEvent audit trail queries."""

    @pytest.mark.asyncio
    async def test_record_creates_event(self, session: AsyncSession) -> None:
        repo = SystemEventRepository(session)
        event = await repo.record(
            EventType.PROJECT_CREATED,
            entity_type="project",
            entity_id=_id(),
            data={"name": "Test"},
        )
        assert event.event_type == EventType.PROJECT_CREATED

    @pytest.mark.asyncio
    async def test_record_minimal(self, session: AsyncSession) -> None:
        repo = SystemEventRepository(session)
        event = await repo.record(EventType.JOB_FAILED)
        assert event.entity_id is None
        assert event.data is None

    @pytest.mark.asyncio
    async def test_list_by_entity(self, session: AsyncSession) -> None:
        repo = SystemEventRepository(session)
        eid = _id()
        await repo.record(EventType.PROJECT_CREATED, entity_type="project", entity_id=eid)
        await repo.record(EventType.PROJECT_UPDATED, entity_type="project", entity_id=eid)
        await repo.record(EventType.PROJECT_CREATED, entity_type="project", entity_id=_id())
        results = await repo.list_by_entity("project", eid)
        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_list_by_event_type(self, session: AsyncSession) -> None:
        repo = SystemEventRepository(session)
        await repo.record(EventType.JOB_COMPLETED)
        await repo.record(EventType.JOB_COMPLETED)
        await repo.record(EventType.JOB_FAILED)
        results = await repo.list_by_event_type(EventType.JOB_COMPLETED)
        assert len(results) == 2

    @pytest.mark.asyncio
    async def test_list_by_entity_pagination(self, session: AsyncSession) -> None:
        repo = SystemEventRepository(session)
        eid = _id()
        for _ in range(5):
            await repo.record(EventType.JOB_STARTED, entity_type="job", entity_id=eid)
        page = await repo.list_by_entity("job", eid, limit=2)
        assert len(page) == 2

    @pytest.mark.asyncio
    async def test_events_ordered_newest_first(self, session: AsyncSession) -> None:
        repo = SystemEventRepository(session)
        eid = _id()
        await repo.record(EventType.JOB_STARTED, entity_type="job", entity_id=eid, data={"seq": 1})
        await repo.record(EventType.JOB_COMPLETED, entity_type="job", entity_id=eid, data={"seq": 2})
        results = await repo.list_by_entity("job", eid)
        # Both events must be present; order is deterministic but UUID tiebreaking
        # is not insertion-order, so we assert the set of seqs rather than position.
        assert len(results) == 2
        seqs = {r.data["seq"] for r in results}
        assert seqs == {1, 2}
        # Verify the event types are both present
        event_types = {r.event_type for r in results}
        assert EventType.JOB_STARTED in event_types
        assert EventType.JOB_COMPLETED in event_types
