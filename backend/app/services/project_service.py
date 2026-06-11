"""Project service — project lifecycle business logic."""

from loguru import logger

from app.constants import EventType, ProjectStatus
from app.models.project import Project
from app.repositories import ProjectRepository, SystemEventRepository


class ProjectService:
    """Manages the project lifecycle: create, read, update, archive, delete.

    Every mutating operation emits a system event so the audit trail stays
    current without callers needing to know about events.

    Args:
        projects: ProjectRepository bound to the current session.
        events: SystemEventRepository bound to the same session.
    """

    def __init__(
        self,
        projects: ProjectRepository,
        events: SystemEventRepository,
    ) -> None:
        self._projects = projects
        self._events = events

    async def create(
        self,
        name: str,
        *,
        description: str | None = None,
        status: str = ProjectStatus.DRAFT,
        metadata: dict | None = None,
    ) -> Project:
        """Create a new project and emit PROJECT_CREATED.

        Args:
            name: Human-readable project name.
            description: Optional longer description.
            status: Initial lifecycle status (default: draft).
            metadata: Optional extensible JSON payload.

        Returns:
            The newly created Project instance.
        """
        data: dict = {"name": name, "status": status}
        if description is not None:
            data["description"] = description
        if metadata is not None:
            data["metadata_"] = metadata

        project = await self._projects.create(data)
        await self._events.record(
            EventType.PROJECT_CREATED,
            entity_type="project",
            entity_id=project.id,
            data={"name": name, "status": status},
        )
        logger.info("Project created id={} name={!r}", project.id, name)
        return project

    async def get(self, project_id: str) -> Project | None:
        """Fetch a project by ID.

        Args:
            project_id: Project UUID.

        Returns:
            Project instance or None if not found.
        """
        return await self._projects.get(project_id)

    async def list(
        self,
        *,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Project]:
        """List projects, optionally filtered by status.

        Args:
            status: Optional ProjectStatus to filter by.
            limit: Maximum number of results.
            offset: Number of results to skip.

        Returns:
            List of Project instances ordered newest first.
        """
        if status is not None:
            return await self._projects.get_by_status(status, limit=limit, offset=offset)
        return await self._projects.list(limit=limit, offset=offset)

    async def count(self, *, status: str | None = None) -> int:
        """Count projects, optionally filtered by status.

        Args:
            status: Optional ProjectStatus to filter by.

        Returns:
            Integer count.
        """
        if status is not None:
            return await self._projects.count(status=status)
        return await self._projects.count()

    async def update(self, project_id: str, data: dict) -> Project:
        """Update project fields and emit PROJECT_UPDATED.

        Args:
            project_id: Project UUID.
            data: Dict of fields to update (name, description, status, metadata_).

        Returns:
            Updated Project instance.

        Raises:
            ValueError: If no project with the given ID exists.
        """
        project = await self._projects.update(project_id, data)
        if project is None:
            raise ValueError(f"Project {project_id!r} not found")
        await self._events.record(
            EventType.PROJECT_UPDATED,
            entity_type="project",
            entity_id=project_id,
            data={"updated_fields": list(data.keys())},
        )
        logger.info("Project updated id={} fields={}", project_id, list(data.keys()))
        return project

    async def delete(self, project_id: str) -> bool:
        """Delete a project and emit PROJECT_DELETED.

        Deleting a project cascades to its assets and jobs at the database
        level (ON DELETE CASCADE).

        Args:
            project_id: Project UUID.

        Returns:
            True if the project was deleted, False if it did not exist.
        """
        deleted = await self._projects.delete(project_id)
        if deleted:
            await self._events.record(
                EventType.PROJECT_DELETED,
                entity_type="project",
                entity_id=project_id,
            )
            logger.info("Project deleted id={}", project_id)
        return deleted
