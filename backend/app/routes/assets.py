"""Asset routes — /v1/assets."""

from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile, status

from app.registry import ServiceRegistry, get_registry
from app.schemas.asset import AssetListResponse, AssetResponse

router = APIRouter(prefix="/v1/assets", tags=["Assets"])


@router.post(
    "/upload",
    response_model=AssetResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Upload asset file",
)
async def upload_asset(
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
    file: UploadFile = File(...),
    project_id: str | None = Form(None),
    asset_type: str = Form("video"),
) -> AssetResponse:
    """Upload a file and register it as an asset.

    The file is saved to storage first; the asset record is created after.
    """
    data = await file.read()
    filename = file.filename or "upload"
    mime_type = file.content_type

    rel_path = registry.storage.save_file(
        project_id or "system", filename, data
    )

    asset = await registry.asset_service.register(
        project_id,
        filename,
        asset_type,
        rel_path,
        size_bytes=len(data),
        mime_type=mime_type,
    )
    return AssetResponse.model_validate(asset)


@router.get("/", response_model=AssetListResponse, summary="List assets")
async def list_assets(
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
    project_id: str | None = Query(None),
    asset_type: str | None = Query(None),
    limit: int = 50,
    offset: int = 0,
) -> AssetListResponse:
    if project_id is not None:
        items = await registry.asset_service.list_by_project(
            project_id, asset_type=asset_type, limit=limit, offset=offset
        )
        total = await registry.asset_service.count_by_project(project_id)
    else:
        from app.repositories import AssetRepository
        from app.database import get_db
        # Fall back to repository list when no project filter is given
        items = await registry.asset_service._assets.list(
            limit=limit, offset=offset
        )
        total = await registry.asset_service._assets.count()
    return AssetListResponse(
        items=[AssetResponse.model_validate(a) for a in items],
        total=total,
    )


@router.get("/{asset_id}", response_model=AssetResponse, summary="Get asset")
async def get_asset(
    asset_id: str,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> AssetResponse:
    asset = await registry.asset_service.get(asset_id)
    if asset is None:
        raise ValueError(f"Asset {asset_id!r} not found")
    return AssetResponse.model_validate(asset)


@router.delete(
    "/{asset_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete asset",
)
async def delete_asset(
    asset_id: str,
    registry: Annotated[ServiceRegistry, Depends(get_registry)],
) -> None:
    deleted = await registry.asset_service.delete(asset_id)
    if not deleted:
        raise ValueError(f"Asset {asset_id!r} not found")
