"""ServiceRegistry — wires repositories and services for a single request.

Usage in routes:
    from app.registry import get_registry, ServiceRegistry
    from typing import Annotated
    from fastapi import Depends

    @router.get("/")
    async def handler(registry: Annotated[ServiceRegistry, Depends(get_registry)]):
        return await registry.project_service.list()

Usage in tests:
    registry = create_registry(session, storage_root=tmp_path)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import AsyncGenerator

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app import config
from app.database import get_db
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


@dataclass(frozen=True)
class ServiceRegistry:
    """Fully-wired service container for a single request lifetime.

    All services share the same AsyncSession so writes from one service
    are visible to reads in another within the same request.

    Attributes:
        project_service: Project lifecycle operations.
        asset_service: Asset registration and file coordination.
        job_service: Job lifecycle and structured logging.
        config_service: Runtime key-value configuration.
        storage: Raw filesystem operations (also used by asset_service).
    """

    project_service: ProjectService
    asset_service: AssetService
    job_service: JobService
    config_service: ConfigService
    storage: StorageService


def create_registry(
    session: AsyncSession,
    *,
    storage_root: Path | None = None,
) -> ServiceRegistry:
    """Build a fully-wired ServiceRegistry from a session.

    Intended for both production (called by get_registry) and tests
    (called directly with a test session and tmp storage root).

    Args:
        session: Active AsyncSession; shared across all repos and services.
        storage_root: Override the filesystem root (default: config.DATA_ROOT).

    Returns:
        A frozen ServiceRegistry ready for use.
    """
    root = storage_root if storage_root is not None else config.DATA_ROOT
    storage = StorageService(root)

    project_repo = ProjectRepository(session)
    asset_repo = AssetRepository(session)
    job_repo = JobRepository(session)
    job_log_repo = JobLogRepository(session)
    setting_repo = SettingRepository(session)
    event_repo = SystemEventRepository(session)

    return ServiceRegistry(
        project_service=ProjectService(project_repo, event_repo),
        asset_service=AssetService(asset_repo, event_repo, storage),
        job_service=JobService(job_repo, job_log_repo, event_repo),
        config_service=ConfigService(setting_repo),
        storage=storage,
    )


async def get_registry(
    session: AsyncSession = Depends(get_db),
) -> ServiceRegistry:
    """FastAPI dependency that yields a request-scoped ServiceRegistry.

    Inject into route handlers with:
        registry: Annotated[ServiceRegistry, Depends(get_registry)]
    """
    return create_registry(session)
