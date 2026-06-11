"""Shared fixtures for unit tests — in-memory DB + service factories."""

from pathlib import Path
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models import Base
from app.repositories import (
    AssetRepository,
    JobLogRepository,
    JobRepository,
    ProjectRepository,
    SettingRepository,
    SystemEventRepository,
)
from app.services.asset_service import AssetService
from app.services.config_service import ConfigService
from app.services.job_service import JobService
from app.services.project_service import ProjectService
from app.services.storage_service import StorageService


# ── Database ──────────────────────────────────────────────────────────────────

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


# ── Storage ───────────────────────────────────────────────────────────────────

@pytest.fixture()
def storage_root(tmp_path: Path) -> Path:
    root = tmp_path / "storage"
    root.mkdir()
    return root


@pytest.fixture()
def storage(storage_root: Path) -> StorageService:
    return StorageService(storage_root)


# ── Repository factories ───────────────────────────────────────────────────────

@pytest.fixture()
def project_repo(session: AsyncSession) -> ProjectRepository:
    return ProjectRepository(session)


@pytest.fixture()
def asset_repo(session: AsyncSession) -> AssetRepository:
    return AssetRepository(session)


@pytest.fixture()
def job_repo(session: AsyncSession) -> JobRepository:
    return JobRepository(session)


@pytest.fixture()
def job_log_repo(session: AsyncSession) -> JobLogRepository:
    return JobLogRepository(session)


@pytest.fixture()
def setting_repo(session: AsyncSession) -> SettingRepository:
    return SettingRepository(session)


@pytest.fixture()
def event_repo(session: AsyncSession) -> SystemEventRepository:
    return SystemEventRepository(session)


# ── Service factories ─────────────────────────────────────────────────────────

@pytest.fixture()
def project_service(project_repo: ProjectRepository, event_repo: SystemEventRepository) -> ProjectService:
    return ProjectService(project_repo, event_repo)


@pytest.fixture()
def asset_service(
    asset_repo: AssetRepository,
    event_repo: SystemEventRepository,
    storage: StorageService,
) -> AssetService:
    return AssetService(asset_repo, event_repo, storage)


@pytest.fixture()
def job_service(
    job_repo: JobRepository,
    job_log_repo: JobLogRepository,
    event_repo: SystemEventRepository,
) -> JobService:
    return JobService(job_repo, job_log_repo, event_repo)


@pytest.fixture()
def config_service(setting_repo: SettingRepository) -> ConfigService:
    return ConfigService(setting_repo)
