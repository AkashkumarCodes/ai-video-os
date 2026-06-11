"""Pydantic v2 schemas for the Video Intelligence API."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ── VideoTranscript ───────────────────────────────────────────────────────────

class VideoTranscriptSegment(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    video_id: str
    start_time: float
    end_time: float
    text: str
    confidence: float | None
    speaker: str | None
    created_at: datetime


class VideoTranscriptResponse(BaseModel):
    segments: list[VideoTranscriptSegment]
    total: int


# ── VideoScene ────────────────────────────────────────────────────────────────

class VideoSceneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    video_id: str
    scene_index: int
    start_time: float
    end_time: float
    scene_type: str | None
    metadata: dict | None = Field(None, validation_alias="metadata_")
    created_at: datetime


class VideoSceneListResponse(BaseModel):
    items: list[VideoSceneResponse]
    total: int


# ── VideoEvent ────────────────────────────────────────────────────────────────

class VideoEventResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    video_id: str
    timestamp: float
    event_type: str
    confidence: float | None
    metadata: dict | None = Field(None, validation_alias="metadata_")
    created_at: datetime


class VideoEventListResponse(BaseModel):
    items: list[VideoEventResponse]
    total: int


# ── Trigger analysis ──────────────────────────────────────────────────────────

class AnalyseVideoRequest(BaseModel):
    video_id: str = Field(..., description="ChannelVideo UUID to analyse")


class VideoAnalysisSummary(BaseModel):
    video_id: str
    transcript_segments: int
    scenes: int
    events: int
    job_id: str
