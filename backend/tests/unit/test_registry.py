"""Unit tests for ServiceRegistry."""

import pytest
from pathlib import Path

from app.registry import ServiceRegistry, create_registry
from app.services.asset_service import AssetService
from app.services.channel_service import ChannelService
from app.services.config_service import ConfigService
from app.services.job_service import JobService
from app.services.project_service import ProjectService
from app.services.storage_service import StorageService
from app.services.video_analysis_service import VideoAnalysisService
from app.services.youtube_collector_service import YoutubeCollectorService


class TestCreateRegistry:
    @pytest.mark.asyncio
    async def test_returns_service_registry(self, session, storage_root: Path) -> None:
        registry = create_registry(session, storage_root=storage_root)
        assert isinstance(registry, ServiceRegistry)

    @pytest.mark.asyncio
    async def test_all_services_populated(self, session, storage_root: Path) -> None:
        registry = create_registry(session, storage_root=storage_root)
        assert isinstance(registry.project_service, ProjectService)
        assert isinstance(registry.asset_service, AssetService)
        assert isinstance(registry.job_service, JobService)
        assert isinstance(registry.config_service, ConfigService)
        assert isinstance(registry.channel_service, ChannelService)
        assert isinstance(registry.youtube_collector, YoutubeCollectorService)
        assert isinstance(registry.video_analysis, VideoAnalysisService)
        assert isinstance(registry.storage, StorageService)

    @pytest.mark.asyncio
    async def test_storage_root_applied(self, session, storage_root: Path) -> None:
        registry = create_registry(session, storage_root=storage_root)
        assert registry.storage._root == storage_root.resolve()

    @pytest.mark.asyncio
    async def test_services_share_same_session(self, session, storage_root: Path) -> None:
        registry = create_registry(session, storage_root=storage_root)
        assert registry.project_service._projects._session is session
        assert registry.asset_service._assets._session is session
        assert registry.job_service._jobs._session is session
        assert registry.config_service._repo._session is session
        assert registry.channel_service._channels._session is session
        assert registry.video_analysis._transcripts._session is session

    @pytest.mark.asyncio
    async def test_registry_is_frozen(self, session, storage_root: Path) -> None:
        registry = create_registry(session, storage_root=storage_root)
        with pytest.raises(Exception):
            registry.project_service = None  # type: ignore[misc]

    @pytest.mark.asyncio
    async def test_services_are_functional(self, session, storage_root: Path) -> None:
        registry = create_registry(session, storage_root=storage_root)
        project = await registry.project_service.create("Registry Test Project")
        assert project.id is not None
        assert project.name == "Registry Test Project"

    @pytest.mark.asyncio
    async def test_cross_service_session_consistency(self, session, storage_root: Path) -> None:
        registry = create_registry(session, storage_root=storage_root)
        project = await registry.project_service.create("Cross Service Test")
        jobs = await registry.job_service.list_by_project(project.id)
        assert jobs == []

    @pytest.mark.asyncio
    async def test_youtube_collector_shares_channel_service(self, session, storage_root: Path) -> None:
        registry = create_registry(session, storage_root=storage_root)
        assert registry.youtube_collector._ch is registry.channel_service

    @pytest.mark.asyncio
    async def test_video_analysis_storage_root(self, session, storage_root: Path) -> None:
        registry = create_registry(session, storage_root=storage_root)
        assert registry.video_analysis._storage_root == storage_root
