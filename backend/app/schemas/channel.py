"""Pydantic v2 schemas for the Channel Intelligence API."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ── Channel ───────────────────────────────────────────────────────────────────

class ChannelSubmit(BaseModel):
    url: str = Field(..., min_length=1, description="Full channel URL")
    platform: str = Field("youtube", description="Platform identifier")
    max_videos: int = Field(10, ge=1, le=100, description="Max videos to analyse")
    video_selection: str = Field("latest", description="latest | popular | hybrid")
    content_type: str = Field("videos", description="videos | shorts | lives | all")


class ChannelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    url: str
    platform: str
    name: str | None
    handle: str | None
    description: str | None
    status: str
    subscriber_count: int | None
    video_count: int | None
    metadata: dict | None = Field(None, validation_alias="metadata_")
    created_at: datetime
    updated_at: datetime


class ChannelListResponse(BaseModel):
    items: list[ChannelResponse]
    total: int


# ── ChannelAnalysis ───────────────────────────────────────────────────────────

class ChannelAnalysisResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    channel_id: str
    job_id: str | None
    status: str
    summary: str | None
    top_topics: list | None
    content_patterns: dict | None
    posting_frequency_days: float | None
    avg_view_count: float | None
    total_videos_analyzed: int
    error_message: str | None
    raw_result: dict | None = None
    content_type: str | None = None
    collection_report: dict | None = None
    created_at: datetime
    updated_at: datetime


# ── ChannelVideo ──────────────────────────────────────────────────────────────

class ChannelVideoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, populate_by_name=True)

    id: str
    channel_id: str
    platform_video_id: str
    title: str
    url: str
    description: str | None
    duration_seconds: int | None
    view_count: int | None
    like_count: int | None
    comment_count: int | None
    published_at: datetime | None
    thumbnail_url: str | None
    metadata: dict | None = Field(None, validation_alias="metadata_")
    created_at: datetime


class ChannelVideoListResponse(BaseModel):
    items: list[ChannelVideoResponse]
    total: int


# ── Channel with latest analysis ──────────────────────────────────────────────

class ChannelDetailResponse(ChannelResponse):
    latest_analysis: ChannelAnalysisResponse | None = None
