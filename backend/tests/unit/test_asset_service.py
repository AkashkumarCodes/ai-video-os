"""Unit tests for AssetService."""

import pytest

from app.constants import AssetType, EventType
from app.services.asset_service import AssetService
from app.services.project_service import ProjectService
from app.services.storage_service import StorageService
from app.repositories import SystemEventRepository


class TestAssetServiceRegister:
    @pytest.mark.asyncio
    async def test_register_creates_asset_record(
        self, asset_service: AssetService, project_service: ProjectService
    ) -> None:
        p = await project_service.create("P")
        asset = await asset_service.register(
            p.id, "clip.mp4", AssetType.VIDEO, "uploads/p/clip.mp4"
        )
        assert asset.id is not None
        assert asset.name == "clip.mp4"

    @pytest.mark.asyncio
    async def test_register_stores_all_optional_fields(
        self, asset_service: AssetService, project_service: ProjectService
    ) -> None:
        p = await project_service.create("P")
        asset = await asset_service.register(
            p.id,
            "data.json",
            AssetType.JSON,
            "uploads/p/data.json",
            size_bytes=1024,
            mime_type="application/json",
            metadata={"source": "yt"},
        )
        assert asset.size_bytes == 1024
        assert asset.mime_type == "application/json"
        assert asset.metadata_ == {"source": "yt"}

    @pytest.mark.asyncio
    async def test_register_emits_asset_uploaded_event(
        self,
        asset_service: AssetService,
        project_service: ProjectService,
        event_repo: SystemEventRepository,
    ) -> None:
        p = await project_service.create("P")
        asset = await asset_service.register(p.id, "v.mp4", AssetType.VIDEO, "some/path.mp4")
        events = await event_repo.list_by_entity("asset", asset.id)
        assert any(e.event_type == EventType.ASSET_UPLOADED for e in events)

    @pytest.mark.asyncio
    async def test_register_allows_null_project(self, asset_service: AssetService) -> None:
        asset = await asset_service.register(None, "sys.json", AssetType.JSON, "sys.json")
        assert asset.project_id is None


class TestAssetServiceGet:
    @pytest.mark.asyncio
    async def test_get_returns_existing_asset(
        self, asset_service: AssetService, project_service: ProjectService
    ) -> None:
        p = await project_service.create("P")
        created = await asset_service.register(p.id, "f.mp4", AssetType.VIDEO, "path")
        fetched = await asset_service.get(created.id)
        assert fetched is not None
        assert fetched.id == created.id

    @pytest.mark.asyncio
    async def test_get_returns_none_for_missing(self, asset_service: AssetService) -> None:
        assert await asset_service.get("00000000-0000-0000-0000-000000000000") is None


class TestAssetServiceListByProject:
    @pytest.mark.asyncio
    async def test_lists_all_assets_for_project(
        self, asset_service: AssetService, project_service: ProjectService
    ) -> None:
        p = await project_service.create("P")
        await asset_service.register(p.id, "a.mp4", AssetType.VIDEO, "a")
        await asset_service.register(p.id, "b.json", AssetType.JSON, "b")
        assets = await asset_service.list_by_project(p.id)
        assert len(assets) == 2

    @pytest.mark.asyncio
    async def test_filters_by_asset_type(
        self, asset_service: AssetService, project_service: ProjectService
    ) -> None:
        p = await project_service.create("P")
        await asset_service.register(p.id, "v.mp4", AssetType.VIDEO, "v")
        await asset_service.register(p.id, "d.json", AssetType.JSON, "d")
        videos = await asset_service.list_by_project(p.id, asset_type=AssetType.VIDEO)
        assert len(videos) == 1
        assert videos[0].type == AssetType.VIDEO

    @pytest.mark.asyncio
    async def test_does_not_return_other_projects_assets(
        self, asset_service: AssetService, project_service: ProjectService
    ) -> None:
        p1 = await project_service.create("P1")
        p2 = await project_service.create("P2")
        await asset_service.register(p1.id, "f.mp4", AssetType.VIDEO, "f")
        assert await asset_service.list_by_project(p2.id) == []


class TestAssetServiceCountByProject:
    @pytest.mark.asyncio
    async def test_count_by_project(
        self, asset_service: AssetService, project_service: ProjectService
    ) -> None:
        p = await project_service.create("P")
        await asset_service.register(p.id, "a", AssetType.VIDEO, "a")
        await asset_service.register(p.id, "b", AssetType.VIDEO, "b")
        assert await asset_service.count_by_project(p.id) == 2


class TestAssetServiceDelete:
    @pytest.mark.asyncio
    async def test_delete_removes_db_record(
        self,
        asset_service: AssetService,
        project_service: ProjectService,
        storage: StorageService,
    ) -> None:
        p = await project_service.create("P")
        rel = storage.save_file(p.id, "clip.mp4", b"data")
        asset = await asset_service.register(p.id, "clip.mp4", AssetType.VIDEO, rel)
        result = await asset_service.delete(asset.id)
        assert result is True
        assert await asset_service.get(asset.id) is None

    @pytest.mark.asyncio
    async def test_delete_removes_file_from_disk(
        self,
        asset_service: AssetService,
        project_service: ProjectService,
        storage: StorageService,
    ) -> None:
        p = await project_service.create("P")
        rel = storage.save_file(p.id, "todelete.mp4", b"bytes")
        asset = await asset_service.register(p.id, "todelete.mp4", AssetType.VIDEO, rel)
        await asset_service.delete(asset.id)
        assert not storage.file_exists(rel)

    @pytest.mark.asyncio
    async def test_delete_succeeds_when_file_missing_from_disk(
        self, asset_service: AssetService, project_service: ProjectService
    ) -> None:
        p = await project_service.create("P")
        asset = await asset_service.register(
            p.id, "ghost.mp4", AssetType.VIDEO, "uploads/ghost/ghost.mp4"
        )
        result = await asset_service.delete(asset.id)
        assert result is True

    @pytest.mark.asyncio
    async def test_delete_returns_false_for_missing(
        self, asset_service: AssetService
    ) -> None:
        assert await asset_service.delete("00000000-0000-0000-0000-000000000000") is False

    @pytest.mark.asyncio
    async def test_delete_emits_asset_deleted_event(
        self,
        asset_service: AssetService,
        project_service: ProjectService,
        event_repo: SystemEventRepository,
    ) -> None:
        p = await project_service.create("P")
        asset = await asset_service.register(p.id, "e.mp4", AssetType.VIDEO, "e")
        asset_id = asset.id
        await asset_service.delete(asset_id)
        events = await event_repo.list_by_entity("asset", asset_id)
        types = [e.event_type for e in events]
        assert EventType.ASSET_DELETED in types
