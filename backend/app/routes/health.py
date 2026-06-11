"""Health and root endpoints."""

from datetime import datetime, timezone
from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text

from app import config
from app.registry import ServiceRegistry, get_registry
from app.schemas.system import HealthCheck, HealthResponse, RootResponse

router = APIRouter(tags=["Health"])


@router.get("/", response_model=RootResponse, summary="Root")
async def root() -> RootResponse:
    """Return a minimal liveness signal."""
    return RootResponse(status="ok", version=config.APP_VERSION)


@router.get("/health", response_model=HealthResponse, summary="Health check")
async def health(
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> HealthResponse:
    """Probe the database and storage layer.

    Returns status 200 even when a subsystem is degraded — the individual
    check fields carry the per-system status so callers can react
    appropriately without treating a degraded state as a server error.
    """
    # Database probe
    try:
        from app.database import engine
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception:
        db_status = "error"

    # Storage probe — just verify the root directory is accessible
    try:
        root = registry.storage._root
        storage_status = "ok" if root.exists() else "error"
    except Exception:
        storage_status = "error"

    overall = "ok" if db_status == "ok" and storage_status == "ok" else "degraded"

    return HealthResponse(
        status=overall,
        version=config.APP_VERSION,
        timestamp=datetime.now(timezone.utc),
        checks=HealthCheck(database=db_status, storage=storage_status),
    )
