"""Pydantic schemas for Job endpoints."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class JobCreate(BaseModel):
    type: str = Field(..., min_length=1)
    project_id: str | None = None
    payload: dict | None = None
    priority: int = 0
    max_retries: int = Field(3, ge=0)


class JobLogResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    job_id: str
    level: str
    message: str
    data: dict | None
    created_at: datetime


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str | None
    type: str
    status: str
    priority: int
    payload: dict | None
    result: dict | None
    error: str | None
    retry_count: int
    max_retries: int
    created_at: datetime
    updated_at: datetime


class JobWithLogsResponse(JobResponse):
    logs: list[JobLogResponse] = []


class JobListResponse(BaseModel):
    items: list[JobResponse]
    total: int
