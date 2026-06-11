"""Project CRUD routes — /v1/projects."""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.registry import ServiceRegistry, get_registry
from app.schemas.project import (
    ProjectCreate,
    ProjectListResponse,
    ProjectResponse,
    ProjectUpdate,
)

router = APIRouter(prefix="/v1/projects", tags=["Projects"])


@router.post(
    "/",
    response_model=ProjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create project",
)
async def create_project(
    body: ProjectCreate,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> ProjectResponse:
    project = await registry.project_service.create(
        body.name,
        description=body.description,
        status=body.status,
        metadata=body.metadata,
    )
    return ProjectResponse.model_validate(project)


@router.get("/", response_model=ProjectListResponse, summary="List projects")
async def list_projects(
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
    status_filter: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> ProjectListResponse:
    items = await registry.project_service.list(
        status=status_filter, limit=limit, offset=offset
    )
    total = await registry.project_service.count(status=status_filter)
    return ProjectListResponse(
        items=[ProjectResponse.model_validate(p) for p in items],
        total=total,
    )


@router.get("/{project_id}", response_model=ProjectResponse, summary="Get project")
async def get_project(
    project_id: str,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> ProjectResponse:
    project = await registry.project_service.get(project_id)
    if project is None:
        raise ValueError(f"Project {project_id!r} not found")
    return ProjectResponse.model_validate(project)


@router.patch("/{project_id}", response_model=ProjectResponse, summary="Update project")
async def update_project(
    project_id: str,
    body: ProjectUpdate,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> ProjectResponse:
    update_data = {}
    if body.name is not None:
        update_data["name"] = body.name
    if body.description is not None:
        update_data["description"] = body.description
    if body.status is not None:
        update_data["status"] = body.status
    if body.metadata is not None:
        update_data["metadata_"] = body.metadata
    project = await registry.project_service.update(project_id, update_data)
    return ProjectResponse.model_validate(project)


@router.delete(
    "/{project_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete project",
)
async def delete_project(
    project_id: str,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> None:
    deleted = await registry.project_service.delete(project_id)
    if not deleted:
        raise ValueError(f"Project {project_id!r} not found")
