"""System info endpoint."""

from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text

from app.registry import ServiceRegistry, get_registry
from app.schemas.system import SystemInfoResponse

router = APIRouter(prefix="/v1/system", tags=["System"])


@router.get("/info", response_model=SystemInfoResponse, summary="System info")
async def system_info(
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> SystemInfoResponse:
    """Return system component statuses."""
    from app import config
    from app.database import engine

    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        db_status = "ok"
    except Exception:
        db_status = "error"

    try:
        storage_status = "ok" if registry.storage._root.exists() else "error"
    except Exception:
        storage_status = "error"

    return SystemInfoResponse(
        version=config.APP_VERSION,
        database=db_status,
        storage=storage_status,
        queue="idle",
    )
