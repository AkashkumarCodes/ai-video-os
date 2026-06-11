"""Unit tests for ProjectService."""

import pytest

from app.constants import EventType, ProjectStatus
from app.services.project_service import ProjectService
from app.repositories import SystemEventRepository


class TestProjectServiceCreate:
    @pytest.mark.asyncio
    async def test_create_returns_project(self, project_service: ProjectService) -> None:
        project = await project_service.create("My Project")
        assert project.id is not None
        assert project.name == "My Project"

    @pytest.mark.asyncio
    async def test_create_defaults_to_draft(self, project_service: ProjectService) -> None:
        project = await project_service.create("Draft Project")
        assert project.status == ProjectStatus.DRAFT

    @pytest.mark.asyncio
    async def test_create_accepts_custom_status(self, project_service: ProjectService) -> None:
        project = await project_service.create("Active", status=ProjectStatus.ACTIVE)
        assert project.status == ProjectStatus.ACTIVE

    @pytest.mark.asyncio
    async def test_create_stores_description(self, project_service: ProjectService) -> None:
        project = await project_service.create("P", description="A longer description")
        assert project.description == "A longer description"

    @pytest.mark.asyncio
    async def test_create_stores_metadata(self, project_service: ProjectService) -> None:
        project = await project_service.create("P", metadata={"channel": "yt123"})
        assert project.metadata_ == {"channel": "yt123"}

    @pytest.mark.asyncio
    async def test_create_emits_system_event(
        self, project_service: ProjectService, event_repo: SystemEventRepository
    ) -> None:
        project = await project_service.create("Event Test")
        events = await event_repo.list_by_entity("project", project.id)
        assert len(events) == 1
        assert events[0].event_type == EventType.PROJECT_CREATED

    @pytest.mark.asyncio
    async def test_create_event_contains_name(
        self, project_service: ProjectService, event_repo: SystemEventRepository
    ) -> None:
        project = await project_service.create("Named Project")
        events = await event_repo.list_by_entity("project", project.id)
        assert events[0].data["name"] == "Named Project"


class TestProjectServiceGet:
    @pytest.mark.asyncio
    async def test_get_returns_existing_project(self, project_service: ProjectService) -> None:
        created = await project_service.create("Find Me")
        fetched = await project_service.get(created.id)
        assert fetched is not None
        assert fetched.id == created.id

    @pytest.mark.asyncio
    async def test_get_returns_none_for_missing(self, project_service: ProjectService) -> None:
        result = await project_service.get("00000000-0000-0000-0000-000000000000")
        assert result is None


class TestProjectServiceList:
    @pytest.mark.asyncio
    async def test_list_returns_all_projects(self, project_service: ProjectService) -> None:
        await project_service.create("A")
        await project_service.create("B")
        projects = await project_service.list()
        assert len(projects) == 2

    @pytest.mark.asyncio
    async def test_list_filters_by_status(self, project_service: ProjectService) -> None:
        await project_service.create("Draft", status=ProjectStatus.DRAFT)
        await project_service.create("Active", status=ProjectStatus.ACTIVE)
        drafts = await project_service.list(status=ProjectStatus.DRAFT)
        assert len(drafts) == 1
        assert drafts[0].status == ProjectStatus.DRAFT

    @pytest.mark.asyncio
    async def test_list_pagination_limit(self, project_service: ProjectService) -> None:
        for i in range(5):
            await project_service.create(f"P{i}")
        page = await project_service.list(limit=3)
        assert len(page) == 3

    @pytest.mark.asyncio
    async def test_list_empty_when_no_projects(self, project_service: ProjectService) -> None:
        assert await project_service.list() == []


class TestProjectServiceCount:
    @pytest.mark.asyncio
    async def test_count_all(self, project_service: ProjectService) -> None:
        await project_service.create("A")
        await project_service.create("B")
        assert await project_service.count() == 2

    @pytest.mark.asyncio
    async def test_count_by_status(self, project_service: ProjectService) -> None:
        await project_service.create("D", status=ProjectStatus.DRAFT)
        await project_service.create("A", status=ProjectStatus.ACTIVE)
        assert await project_service.count(status=ProjectStatus.DRAFT) == 1
        assert await project_service.count(status=ProjectStatus.ACTIVE) == 1


class TestProjectServiceUpdate:
    @pytest.mark.asyncio
    async def test_update_changes_name(self, project_service: ProjectService) -> None:
        p = await project_service.create("Old Name")
        updated = await project_service.update(p.id, {"name": "New Name"})
        assert updated.name == "New Name"

    @pytest.mark.asyncio
    async def test_update_changes_status(self, project_service: ProjectService) -> None:
        p = await project_service.create("P")
        updated = await project_service.update(p.id, {"status": ProjectStatus.ACTIVE})
        assert updated.status == ProjectStatus.ACTIVE

    @pytest.mark.asyncio
    async def test_update_emits_event(
        self, project_service: ProjectService, event_repo: SystemEventRepository
    ) -> None:
        p = await project_service.create("P")
        await project_service.update(p.id, {"name": "Changed"})
        events = await event_repo.list_by_entity("project", p.id)
        types = [e.event_type for e in events]
        assert EventType.PROJECT_UPDATED in types

    @pytest.mark.asyncio
    async def test_update_raises_for_missing_project(
        self, project_service: ProjectService
    ) -> None:
        with pytest.raises(ValueError, match="not found"):
            await project_service.update("00000000-0000-0000-0000-000000000000", {"name": "X"})


class TestProjectServiceDelete:
    @pytest.mark.asyncio
    async def test_delete_returns_true(self, project_service: ProjectService) -> None:
        p = await project_service.create("To Delete")
        assert await project_service.delete(p.id) is True

    @pytest.mark.asyncio
    async def test_delete_removes_project(self, project_service: ProjectService) -> None:
        p = await project_service.create("Gone")
        await project_service.delete(p.id)
        assert await project_service.get(p.id) is None

    @pytest.mark.asyncio
    async def test_delete_returns_false_for_missing(
        self, project_service: ProjectService
    ) -> None:
        assert await project_service.delete("00000000-0000-0000-0000-000000000000") is False

    @pytest.mark.asyncio
    async def test_delete_emits_event(
        self, project_service: ProjectService, event_repo: SystemEventRepository
    ) -> None:
        p = await project_service.create("Ephemeral")
        pid = p.id
        await project_service.delete(pid)
        events = await event_repo.list_by_entity("project", pid)
        types = [e.event_type for e in events]
        assert EventType.PROJECT_DELETED in types
