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
    ChannelAnalysisRepository,
    ChannelRepository,
    ChannelVideoRepository,
    JobLogRepository,
    JobRepository,
    ProjectRepository,
    SettingRepository,
    SystemEventRepository,
    VideoEventRepository,
    VideoSceneRepository,
    VideoTranscriptRepository,
)
from app.services.asset_service import AssetService
from app.services.channel_service import ChannelService
from app.services.config_service import ConfigService
from app.services.job_service import JobService
from app.services.project_service import ProjectService
from app.services.storage_service import StorageService
from app.services.video_analysis_service import VideoAnalysisService
from app.services.youtube_collector_service import YoutubeCollectorService


@dataclass(frozen=True)
class ServiceRegistry:
    """Fully-wired service container for a single request lifetime."""

    session: AsyncSession
    project_service: ProjectService
    asset_service: AssetService
    job_service: JobService
    config_service: ConfigService
    channel_service: ChannelService
    youtube_collector: YoutubeCollectorService
    video_analysis: VideoAnalysisService
    storage: StorageService


def create_registry(
    session: AsyncSession,
    *,
    storage_root: Path | None = None,
) -> ServiceRegistry:
    """Build a fully-wired ServiceRegistry from a session."""
    root = storage_root if storage_root is not None else config.DATA_ROOT
    storage = StorageService(root)

    project_repo = ProjectRepository(session)
    asset_repo = AssetRepository(session)
    job_repo = JobRepository(session)
    job_log_repo = JobLogRepository(session)
    setting_repo = SettingRepository(session)
    event_repo = SystemEventRepository(session)
    channel_repo = ChannelRepository(session)
    channel_video_repo = ChannelVideoRepository(session)
    channel_analysis_repo = ChannelAnalysisRepository(session)
    transcript_repo = VideoTranscriptRepository(session)
    scene_repo = VideoSceneRepository(session)
    video_event_repo = VideoEventRepository(session)

    channel_service = ChannelService(
        channel_repo, channel_video_repo, channel_analysis_repo, event_repo,
        transcript_repo, scene_repo, video_event_repo,
    )

    return ServiceRegistry(
        session=session,
        project_service=ProjectService(project_repo, event_repo),
        asset_service=AssetService(asset_repo, event_repo, storage),
        job_service=JobService(job_repo, job_log_repo, event_repo),
        config_service=ConfigService(setting_repo),
        channel_service=channel_service,
        youtube_collector=YoutubeCollectorService(channel_service),
        video_analysis=VideoAnalysisService(transcript_repo, scene_repo, video_event_repo, root),
        storage=storage,
    )


async def get_registry(
    session: AsyncSession = Depends(get_db),
) -> ServiceRegistry:
    """FastAPI dependency that yields a request-scoped ServiceRegistry."""
    return create_registry(session)
