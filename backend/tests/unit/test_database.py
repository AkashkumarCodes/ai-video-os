"""
Unit tests for the database layer — models, relationships, and init_db().

All tests use an in-memory SQLite database so no files are created on disk.
Network isolation is not needed here; all I/O is local SQLite.
"""

import uuid
from datetime import datetime

import pytest
import pytest_asyncio
from sqlalchemy import inspect, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.constants import (
    AssetType,
    EventType,
    JobLogLevel,
    JobStatus,
    JobType,
    ProjectStatus,
)
from app.models import Asset, Base, Job, JobLog, Project, Setting, SystemEvent


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest_asyncio.fixture()
async def db_engine():
    """Create a fresh in-memory async engine for each test."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.execute(text("PRAGMA foreign_keys = ON"))
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture()
async def db_session(db_engine):
    """Yield a session bound to the in-memory engine.

    Rolls back after each test for isolation.
    """
    factory = async_sessionmaker(bind=db_engine, expire_on_commit=False)
    async with factory() as session:
        yield session
        await session.rollback()


def _uuid() -> str:
    return str(uuid.uuid4())


# ── Table existence ────────────────────────────────────────────────────────────

class TestTablesExist:
    """All six tables are created by Base.metadata.create_all."""

    @pytest.mark.asyncio
    async def test_all_tables_created(self, db_engine) -> None:
        expected = {
            "projects", "assets", "jobs", "job_logs", "settings", "system_events",
            "channels", "channel_videos", "channel_analyses",
            "video_transcripts", "video_scenes", "video_events",
        }
        async with db_engine.connect() as conn:
            table_names = await conn.run_sync(
                lambda sync_conn: set(inspect(sync_conn).get_table_names())
            )
        assert expected == table_names

    @pytest.mark.asyncio
    async def test_projects_columns(self, db_engine) -> None:
        async with db_engine.connect() as conn:
            cols = await conn.run_sync(
                lambda c: {col["name"] for col in inspect(c).get_columns("projects")}
            )
        assert {"id", "name", "description", "status", "metadata",
                "created_at", "updated_at"} == cols

    @pytest.mark.asyncio
    async def test_assets_columns(self, db_engine) -> None:
        async with db_engine.connect() as conn:
            cols = await conn.run_sync(
                lambda c: {col["name"] for col in inspect(c).get_columns("assets")}
            )
        assert {"id", "project_id", "name", "type", "path",
                "size_bytes", "mime_type", "metadata",
                "created_at", "updated_at"} == cols

    @pytest.mark.asyncio
    async def test_jobs_columns(self, db_engine) -> None:
        async with db_engine.connect() as conn:
            cols = await conn.run_sync(
                lambda c: {col["name"] for col in inspect(c).get_columns("jobs")}
            )
        assert {"id", "project_id", "type", "status", "priority",
                "payload", "result", "error", "retry_count", "max_retries",
                "created_at", "updated_at"} == cols

    @pytest.mark.asyncio
    async def test_system_events_columns(self, db_engine) -> None:
        async with db_engine.connect() as conn:
            cols = await conn.run_sync(
                lambda c: {col["name"] for col in inspect(c).get_columns("system_events")}
            )
        assert {"id", "event_type", "entity_type", "entity_id",
                "data", "created_at", "updated_at"} == cols


# ── Project CRUD ───────────────────────────────────────────────────────────────

class TestProjectModel:
    """Project inserts, reads, defaults, and UUID key."""

    @pytest.mark.asyncio
    async def test_create_minimal_project(self, db_session: AsyncSession) -> None:
        project = Project(id=_uuid(), name="Test Project")
        db_session.add(project)
        await db_session.flush()
        assert project.id is not None
        assert project.name == "Test Project"

    @pytest.mark.asyncio
    async def test_status_defaults_to_draft(self, db_session: AsyncSession) -> None:
        project = Project(id=_uuid(), name="Draft Project")
        db_session.add(project)
        await db_session.flush()
        assert project.status == ProjectStatus.DRAFT

    @pytest.mark.asyncio
    async def test_metadata_json_roundtrip(self, db_session: AsyncSession) -> None:
        data = {"channel_url": "https://youtube.com/@test", "subscribers": 1000}
        project = Project(id=_uuid(), name="Meta Project", metadata_=data)
        db_session.add(project)
        await db_session.flush()
        await db_session.refresh(project)
        assert project.metadata_ == data

    @pytest.mark.asyncio
    async def test_description_nullable(self, db_session: AsyncSession) -> None:
        project = Project(id=_uuid(), name="No Desc")
        db_session.add(project)
        await db_session.flush()
        assert project.description is None

    @pytest.mark.asyncio
    async def test_repr(self, db_session: AsyncSession) -> None:
        pid = _uuid()
        project = Project(id=pid, name="Repr Test")
        assert pid in repr(project)


# ── Asset CRUD ─────────────────────────────────────────────────────────────────

class TestAssetModel:
    """Asset inserts and FK to project."""

    @pytest.mark.asyncio
    async def test_create_asset_with_project(self, db_session: AsyncSession) -> None:
        project = Project(id=_uuid(), name="Asset Owner")
        db_session.add(project)
        await db_session.flush()

        asset = Asset(
            id=_uuid(),
            project_id=project.id,
            name="gameplay.mp4",
            type=AssetType.VIDEO,
            path="uploads/gameplay.mp4",
            size_bytes=104857600,
            mime_type="video/mp4",
        )
        db_session.add(asset)
        await db_session.flush()
        assert asset.project_id == project.id

    @pytest.mark.asyncio
    async def test_asset_without_project(self, db_session: AsyncSession) -> None:
        asset = Asset(
            id=_uuid(),
            name="orphan.json",
            type=AssetType.JSON,
            path="analysis/orphan.json",
        )
        db_session.add(asset)
        await db_session.flush()
        assert asset.project_id is None

    @pytest.mark.asyncio
    async def test_all_asset_types_storable(self, db_session: AsyncSession) -> None:
        for asset_type in AssetType:
            asset = Asset(
                id=_uuid(),
                name=f"file_{asset_type}",
                type=asset_type,
                path=f"uploads/{asset_type}/file",
            )
            db_session.add(asset)
        await db_session.flush()


# ── Job CRUD ───────────────────────────────────────────────────────────────────

class TestJobModel:
    """Job inserts, defaults, and FK to project."""

    @pytest.mark.asyncio
    async def test_create_job_defaults(self, db_session: AsyncSession) -> None:
        job = Job(id=_uuid(), type=JobType.ANALYZE_CHANNEL)
        db_session.add(job)
        await db_session.flush()
        assert job.status == JobStatus.PENDING
        assert job.priority == 0
        assert job.retry_count == 0
        assert job.max_retries == 3

    @pytest.mark.asyncio
    async def test_job_payload_roundtrip(self, db_session: AsyncSession) -> None:
        payload = {"channel_url": "https://youtube.com/@mkbhd", "depth": 50}
        job = Job(id=_uuid(), type=JobType.ANALYZE_CHANNEL, payload=payload)
        db_session.add(job)
        await db_session.flush()
        await db_session.refresh(job)
        assert job.payload == payload

    @pytest.mark.asyncio
    async def test_all_job_types_storable(self, db_session: AsyncSession) -> None:
        for job_type in JobType:
            job = Job(id=_uuid(), type=job_type)
            db_session.add(job)
        await db_session.flush()

    @pytest.mark.asyncio
    async def test_job_linked_to_project(self, db_session: AsyncSession) -> None:
        project = Project(id=_uuid(), name="Job Owner")
        db_session.add(project)
        await db_session.flush()

        job = Job(id=_uuid(), type=JobType.RENDER_VIDEO, project_id=project.id)
        db_session.add(job)
        await db_session.flush()
        assert job.project_id == project.id


# ── JobLog CRUD ────────────────────────────────────────────────────────────────

class TestJobLogModel:
    """JobLog inserts and FK cascade."""

    @pytest.mark.asyncio
    async def test_create_job_log(self, db_session: AsyncSession) -> None:
        job = Job(id=_uuid(), type=JobType.ANALYZE_GAMEPLAY)
        db_session.add(job)
        await db_session.flush()

        log = JobLog(
            id=_uuid(),
            job_id=job.id,
            level=JobLogLevel.INFO,
            message="Worker started",
        )
        db_session.add(log)
        await db_session.flush()
        assert log.job_id == job.id

    @pytest.mark.asyncio
    async def test_log_data_json(self, db_session: AsyncSession) -> None:
        job = Job(id=_uuid(), type=JobType.ANALYZE_GAMEPLAY)
        db_session.add(job)
        await db_session.flush()

        log = JobLog(
            id=_uuid(),
            job_id=job.id,
            level=JobLogLevel.ERROR,
            message="Fetch failed",
            data={"status_code": 404, "url": "https://example.com"},
        )
        db_session.add(log)
        await db_session.flush()
        await db_session.refresh(log)
        assert log.data["status_code"] == 404

    @pytest.mark.asyncio
    async def test_all_log_levels_storable(self, db_session: AsyncSession) -> None:
        job = Job(id=_uuid(), type=JobType.GENERATE_IDEAS)
        db_session.add(job)
        await db_session.flush()
        for level in JobLogLevel:
            log = JobLog(id=_uuid(), job_id=job.id, level=level, message=f"msg_{level}")
            db_session.add(log)
        await db_session.flush()


# ── Setting CRUD ───────────────────────────────────────────────────────────────

class TestSettingModel:
    """Setting inserts and unique key constraint."""

    @pytest.mark.asyncio
    async def test_create_setting(self, db_session: AsyncSession) -> None:
        setting = Setting(
            id=_uuid(),
            key="feature.channel_analysis",
            value=True,
            description="Enable channel analysis feature",
        )
        db_session.add(setting)
        await db_session.flush()
        assert setting.key == "feature.channel_analysis"

    @pytest.mark.asyncio
    async def test_setting_value_any_json_type(self, db_session: AsyncSession) -> None:
        for key, value in [
            ("str_setting", "hello"),
            ("int_setting", 42),
            ("bool_setting", False),
            ("dict_setting", {"a": 1}),
            ("list_setting", [1, 2, 3]),
        ]:
            db_session.add(Setting(id=_uuid(), key=key, value=value))
        await db_session.flush()

    @pytest.mark.asyncio
    async def test_duplicate_key_raises(self, db_session: AsyncSession) -> None:
        from sqlalchemy.exc import IntegrityError
        db_session.add(Setting(id=_uuid(), key="dup.key", value=1))
        await db_session.flush()
        db_session.add(Setting(id=_uuid(), key="dup.key", value=2))
        with pytest.raises(IntegrityError):
            await db_session.flush()


# ── SystemEvent CRUD ───────────────────────────────────────────────────────────

class TestSystemEventModel:
    """SystemEvent inserts and audit trail integrity."""

    @pytest.mark.asyncio
    async def test_create_system_event(self, db_session: AsyncSession) -> None:
        event = SystemEvent(
            id=_uuid(),
            event_type=EventType.PROJECT_CREATED,
            entity_type="project",
            entity_id=_uuid(),
            data={"name": "My Project"},
        )
        db_session.add(event)
        await db_session.flush()
        assert event.event_type == EventType.PROJECT_CREATED

    @pytest.mark.asyncio
    async def test_event_survives_without_entity(self, db_session: AsyncSession) -> None:
        event = SystemEvent(
            id=_uuid(),
            event_type=EventType.JOB_FAILED,
        )
        db_session.add(event)
        await db_session.flush()
        assert event.entity_id is None

    @pytest.mark.asyncio
    async def test_all_event_types_storable(self, db_session: AsyncSession) -> None:
        for event_type in EventType:
            event = SystemEvent(id=_uuid(), event_type=event_type)
            db_session.add(event)
        await db_session.flush()

    @pytest.mark.asyncio
    async def test_entity_id_not_fk_constrained(self, db_session: AsyncSession) -> None:
        """entity_id is intentionally NOT a FK so events survive entity deletion."""
        nonexistent_id = _uuid()
        event = SystemEvent(
            id=_uuid(),
            event_type=EventType.PROJECT_DELETED,
            entity_type="project",
            entity_id=nonexistent_id,
        )
        db_session.add(event)
        # Must not raise IntegrityError
        await db_session.flush()


# ── Cascade behaviour ─────────────────────────────────────────────────────────

class TestCascades:
    """Deleting a project cascades to assets and jobs."""

    @pytest.mark.asyncio
    async def test_delete_project_cascades_assets(self, db_session: AsyncSession) -> None:
        from sqlalchemy import select
        project = Project(id=_uuid(), name="Cascade Test")
        db_session.add(project)
        await db_session.flush()

        asset = Asset(
            id=_uuid(), project_id=project.id,
            name="file.mp4", type=AssetType.VIDEO, path="uploads/file.mp4",
        )
        db_session.add(asset)
        await db_session.flush()
        asset_id = asset.id

        await db_session.delete(project)
        await db_session.flush()

        result = await db_session.execute(
            select(Asset).where(Asset.id == asset_id)
        )
        assert result.scalar_one_or_none() is None

    @pytest.mark.asyncio
    async def test_delete_job_cascades_logs(self, db_session: AsyncSession) -> None:
        from sqlalchemy import select
        job = Job(id=_uuid(), type=JobType.RENDER_VIDEO)
        db_session.add(job)
        await db_session.flush()

        log = JobLog(id=_uuid(), job_id=job.id, level=JobLogLevel.INFO, message="ok")
        db_session.add(log)
        await db_session.flush()
        log_id = log.id

        await db_session.delete(job)
        await db_session.flush()

        result = await db_session.execute(
            select(JobLog).where(JobLog.id == log_id)
        )
        assert result.scalar_one_or_none() is None


# ── init_db() ─────────────────────────────────────────────────────────────────

class TestInitDb:
    """init_db() creates tables and is idempotent."""

    @pytest.mark.asyncio
    async def test_init_db_creates_tables(self, monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
        import importlib
        db_path = tmp_path / "test_init.db"
        monkeypatch.setenv("DB_URL", f"sqlite+aiosqlite:///{db_path}")

        import app.database as db_module
        importlib.reload(db_module)

        await db_module.init_db()

        async with db_module.engine.connect() as conn:
            tables = await conn.run_sync(
                lambda c: set(inspect(c).get_table_names())
            )
        assert "projects" in tables
        assert "jobs" in tables
        await db_module.engine.dispose()

    @pytest.mark.asyncio
    async def test_init_db_idempotent(self, monkeypatch: pytest.MonkeyPatch, tmp_path) -> None:
        import importlib
        db_path = tmp_path / "test_idem.db"
        monkeypatch.setenv("DB_URL", f"sqlite+aiosqlite:///{db_path}")

        import app.database as db_module
        importlib.reload(db_module)

        await db_module.init_db()
        # Second call must not raise
        await db_module.init_db()
        await db_module.engine.dispose()
