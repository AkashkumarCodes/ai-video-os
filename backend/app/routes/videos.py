"""Video Intelligence routes — /v1/videos."""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.constants import JobType
from app.registry import ServiceRegistry, get_registry
from app.schemas.video import (
    AnalyseVideoRequest,
    VideoAnalysisSummary,
    VideoEventListResponse,
    VideoEventResponse,
    VideoSceneListResponse,
    VideoSceneResponse,
    VideoTranscriptResponse,
    VideoTranscriptSegment,
)

router = APIRouter(prefix="/v1/videos", tags=["Video Intelligence"])


@router.post(
    "/{video_id}/analyse",
    response_model=VideoAnalysisSummary,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Enqueue full video analysis (transcription + scenes + events)",
)
async def trigger_analysis(
    video_id: str,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> VideoAnalysisSummary:
    """Create and enqueue an EXTRACT_EVENTS job for the given ChannelVideo."""
    video = await registry.channel_service._videos.get(video_id)
    if video is None:
        raise ValueError(f"ChannelVideo {video_id!r} not found")

    job = await registry.job_service.create_job(
        JobType.EXTRACT_EVENTS,
        payload={"video_id": video_id, "url": video.url},
    )
    return VideoAnalysisSummary(
        video_id=video_id,
        transcript_segments=0,
        scenes=0,
        events=0,
        job_id=job.id,
    )


@router.get(
    "/{video_id}/transcript",
    response_model=VideoTranscriptResponse,
    summary="Get transcript segments for a video",
)
async def get_transcript(
    video_id: str,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
    limit: int = 500,
    offset: int = 0,
) -> VideoTranscriptResponse:
    video = await registry.channel_service._videos.get(video_id)
    if video is None:
        raise ValueError(f"ChannelVideo {video_id!r} not found")

    segments = await registry.video_analysis._transcripts.list_by_video(
        video_id, limit=limit, offset=offset
    )
    total = await registry.video_analysis._transcripts.count(video_id=video_id)
    return VideoTranscriptResponse(
        segments=[VideoTranscriptSegment.model_validate(s) for s in segments],
        total=total,
    )


@router.get(
    "/{video_id}/scenes",
    response_model=VideoSceneListResponse,
    summary="Get detected scenes for a video",
)
async def get_scenes(
    video_id: str,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
    limit: int = 500,
    offset: int = 0,
) -> VideoSceneListResponse:
    video = await registry.channel_service._videos.get(video_id)
    if video is None:
        raise ValueError(f"ChannelVideo {video_id!r} not found")

    scenes = await registry.video_analysis._scenes.list_by_video(
        video_id, limit=limit, offset=offset
    )
    total = await registry.video_analysis._scenes.count(video_id=video_id)
    return VideoSceneListResponse(
        items=[VideoSceneResponse.model_validate(s) for s in scenes],
        total=total,
    )


@router.get(
    "/{video_id}/events",
    response_model=VideoEventListResponse,
    summary="Get detected events for a video",
)
async def get_events(
    video_id: str,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
    event_type: str | None = Query(None, description="Filter by event type"),
    limit: int = 500,
    offset: int = 0,
) -> VideoEventListResponse:
    video = await registry.channel_service._videos.get(video_id)
    if video is None:
        raise ValueError(f"ChannelVideo {video_id!r} not found")

    events = await registry.video_analysis._events.list_by_video(
        video_id, event_type=event_type, limit=limit, offset=offset
    )
    total = await registry.video_analysis._events.count(video_id=video_id)
    return VideoEventListResponse(
        items=[VideoEventResponse.model_validate(e) for e in events],
        total=total,
    )
