"""Pydantic schemas for health and system endpoints."""

from datetime import datetime

from pydantic import BaseModel


class RootResponse(BaseModel):
    status: str
    version: str


class HealthCheck(BaseModel):
    database: str
    storage: str


class HealthResponse(BaseModel):
    status: str
    version: str
    timestamp: datetime
    checks: HealthCheck


class SystemInfoResponse(BaseModel):
    version: str
    database: str
    storage: str
    queue: str
