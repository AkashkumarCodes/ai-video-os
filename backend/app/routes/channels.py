"""Channel Intelligence routes — /v1/channels."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status

from app import config
from app.constants import JobType
from app.registry import ServiceRegistry, get_registry
from app.schemas.channel import (
    ChannelAnalysisResponse,
    ChannelDetailResponse,
    ChannelListResponse,
    ChannelResponse,
    ChannelSubmit,
    ChannelVideoListResponse,
    ChannelVideoResponse,
)

router = APIRouter(prefix="/v1/channels", tags=["Channel Intelligence"])


@router.post(
    "/",
    response_model=ChannelDetailResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Submit channel for analysis",
)
async def submit_channel(
    body: ChannelSubmit,
    request: Request,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> ChannelDetailResponse:
    channel = await registry.channel_service.submit(body.url, platform=body.platform)

    job = await registry.job_service.create_job(
        JobType.ANALYZE_CHANNEL,
        payload={
            "channel_id":      channel.id,
            "url":             channel.url,
            "max_videos":      body.max_videos,
            "video_selection": body.video_selection,
            "content_type":    body.content_type,
        },
    )

    await registry.channel_service.create_analysis(channel.id, job_id=job.id)

    queue = getattr(request.app.state, "queue", None)
    if queue is not None:
        await registry.session.commit()
        await queue.enqueue(job.id)

    latest = await registry.channel_service.get_latest_analysis(channel.id)
    return ChannelDetailResponse(
        **ChannelResponse.model_validate(channel).model_dump(),
        latest_analysis=ChannelAnalysisResponse.model_validate(latest) if latest else None,
    )


@router.get("/", response_model=ChannelListResponse, summary="List channels")
async def list_channels(
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
    status_filter: str | None = Query(None, alias="status"),
    limit: int = 50,
    offset: int = 0,
) -> ChannelListResponse:
    items = await registry.channel_service.list(
        status=status_filter, limit=limit, offset=offset
    )
    total = await registry.channel_service.count(status=status_filter)
    return ChannelListResponse(
        items=[ChannelResponse.model_validate(c) for c in items],
        total=total,
    )


@router.get("/{channel_id}", response_model=ChannelDetailResponse, summary="Get channel")
async def get_channel(
    channel_id: str,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> ChannelDetailResponse:
    channel = await registry.channel_service.get(channel_id)
    if channel is None:
        raise ValueError(f"Channel {channel_id!r} not found")
    latest = await registry.channel_service.get_latest_analysis(channel_id)
    return ChannelDetailResponse(
        **ChannelResponse.model_validate(channel).model_dump(),
        latest_analysis=ChannelAnalysisResponse.model_validate(latest) if latest else None,
    )


@router.delete(
    "/{channel_id}",
    summary="Delete channel and all related data",
    status_code=status.HTTP_200_OK,
)
async def delete_channel(
    channel_id: str,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> dict:
    report = await registry.channel_service.delete_channel(
        channel_id, storage_root=config.DATA_ROOT
    )
    return {"success": True, "deleted": report}


@router.post(
    "/{channel_id}/reanalyze",
    response_model=ChannelDetailResponse,
    summary="Re-queue a channel for analysis",
    status_code=status.HTTP_201_CREATED,
)
async def reanalyze_channel(
    channel_id: str,
    request: Request,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> ChannelDetailResponse:
    channel = await registry.channel_service.get(channel_id)
    if channel is None:
        raise ValueError(f"Channel {channel_id!r} not found")

    job = await registry.job_service.create_job(
        JobType.ANALYZE_CHANNEL,
        payload={"channel_id": channel.id, "url": channel.url, "max_videos": 25},
    )

    await registry.channel_service.reanalyze(channel_id, job_id=job.id)

    queue = getattr(request.app.state, "queue", None)
    if queue is not None:
        await registry.session.commit()
        await queue.enqueue(job.id)

    latest = await registry.channel_service.get_latest_analysis(channel_id)
    channel_fresh = await registry.channel_service.get(channel_id)
    return ChannelDetailResponse(
        **ChannelResponse.model_validate(channel_fresh).model_dump(),
        latest_analysis=ChannelAnalysisResponse.model_validate(latest) if latest else None,
    )


@router.get(
    "/{channel_id}/analysis",
    response_model=ChannelAnalysisResponse,
    summary="Get latest analysis",
)
async def get_latest_analysis(
    channel_id: str,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> ChannelAnalysisResponse:
    channel = await registry.channel_service.get(channel_id)
    if channel is None:
        raise ValueError(f"Channel {channel_id!r} not found")
    analysis = await registry.channel_service.get_latest_analysis(channel_id)
    if analysis is None:
        raise ValueError(f"No analysis found for channel {channel_id!r}")
    return ChannelAnalysisResponse.model_validate(analysis)


@router.get(
    "/{channel_id}/videos",
    response_model=ChannelVideoListResponse,
    summary="List channel videos",
)
async def list_channel_videos(
    channel_id: str,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
    limit: int = 50,
    offset: int = 0,
) -> ChannelVideoListResponse:
    channel = await registry.channel_service.get(channel_id)
    if channel is None:
        raise ValueError(f"Channel {channel_id!r} not found")
    videos = await registry.channel_service.list_videos(
        channel_id, limit=limit, offset=offset
    )
    total = await registry.channel_service._videos.count(channel_id=channel_id)
    return ChannelVideoListResponse(
        items=[ChannelVideoResponse.model_validate(v) for v in videos],
        total=total,
    )

