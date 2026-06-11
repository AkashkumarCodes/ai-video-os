"""Job routes — /v1/jobs."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.registry import ServiceRegistry, get_registry
from app.schemas.job import JobCreate, JobListResponse, JobResponse, JobWithLogsResponse

router = APIRouter(prefix="/v1/jobs", tags=["Jobs"])


@router.post(
    "/",
    response_model=JobResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create job",
)
async def create_job(
    body: JobCreate,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> JobResponse:
    job = await registry.job_service.create_job(
        body.type,
        project_id=body.project_id,
        payload=body.payload,
        priority=body.priority,
        max_retries=body.max_retries,
    )
    return JobResponse.model_validate(job)


@router.get("/", response_model=JobListResponse, summary="List jobs")
async def list_jobs(
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
    status_filter: str | None = Query(None, alias="status"),
    project_id: str | None = Query(None),
    limit: int = 50,
    offset: int = 0,
) -> JobListResponse:
    if project_id is not None:
        items = await registry.job_service.list_by_project(
            project_id, status=status_filter, limit=limit, offset=offset
        )
    elif status_filter is not None:
        items = await registry.job_service.list_by_status(
            status_filter, limit=limit, offset=offset
        )
    else:
        items = await registry.job_service._jobs.list(limit=limit, offset=offset)

    total = await registry.job_service._jobs.count()
    return JobListResponse(
        items=[JobResponse.model_validate(j) for j in items],
        total=total,
    )


@router.get("/{job_id}", response_model=JobWithLogsResponse, summary="Get job with logs")
async def get_job(
    job_id: str,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> JobWithLogsResponse:
    job = await registry.job_service.get(job_id)
    if job is None:
        raise ValueError(f"Job {job_id!r} not found")
    logs = await registry.job_service._job_logs.list_by_job(job_id)
    from app.schemas.job import JobLogResponse
    return JobWithLogsResponse(
        **JobResponse.model_validate(job).model_dump(),
        logs=[JobLogResponse.model_validate(lg) for lg in logs],
    )


@router.post(
    "/{job_id}/retry",
    response_model=JobResponse,
    summary="Retry failed job",
)
async def retry_job(
    job_id: str,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> JobResponse:
    job = await registry.job_service.retry_job(job_id)
    return JobResponse.model_validate(job)
