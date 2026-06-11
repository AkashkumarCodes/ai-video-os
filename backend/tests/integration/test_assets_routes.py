"""Integration tests for /v1/assets routes."""

import io

import pytest
from httpx import AsyncClient


class TestUploadAsset:
    @pytest.mark.asyncio
    async def test_upload_returns_201(self, client: AsyncClient) -> None:
        p = (await client.post("/v1/projects/", json={"name": "P"})).json()
        r = await client.post(
            "/v1/assets/upload",
            data={"project_id": p["id"], "asset_type": "video"},
            files={"file": ("clip.mp4", b"fake video bytes", "video/mp4")},
        )
        assert r.status_code == 201

    @pytest.mark.asyncio
    async def test_upload_stores_name(self, client: AsyncClient) -> None:
        p = (await client.post("/v1/projects/", json={"name": "P"})).json()
        r = await client.post(
            "/v1/assets/upload",
            data={"project_id": p["id"], "asset_type": "video"},
            files={"file": ("myfile.mp4", b"data", "video/mp4")},
        )
        assert r.json()["name"] == "myfile.mp4"

    @pytest.mark.asyncio
    async def test_upload_stores_size(self, client: AsyncClient) -> None:
        p = (await client.post("/v1/projects/", json={"name": "P"})).json()
        content = b"12345"
        r = await client.post(
            "/v1/assets/upload",
            data={"project_id": p["id"], "asset_type": "video"},
            files={"file": ("f.mp4", content, "video/mp4")},
        )
        assert r.json()["size_bytes"] == len(content)

    @pytest.mark.asyncio
    async def test_upload_without_project_id(self, client: AsyncClient) -> None:
        r = await client.post(
            "/v1/assets/upload",
            data={"asset_type": "json"},
            files={"file": ("data.json", b"{}", "application/json")},
        )
        assert r.status_code == 201
        assert r.json()["project_id"] is None


class TestListAssets:
    @pytest.mark.asyncio
    async def test_list_empty_initially(self, client: AsyncClient) -> None:
        r = await client.get("/v1/assets/")
        assert r.status_code == 200
        assert r.json()["items"] == []

    @pytest.mark.asyncio
    async def test_list_by_project(self, client: AsyncClient) -> None:
        p = (await client.post("/v1/projects/", json={"name": "P"})).json()
        await client.post(
            "/v1/assets/upload",
            data={"project_id": p["id"], "asset_type": "video"},
            files={"file": ("a.mp4", b"x", "video/mp4")},
        )
        r = await client.get(f"/v1/assets/?project_id={p['id']}")
        assert len(r.json()["items"]) == 1

    @pytest.mark.asyncio
    async def test_list_filter_by_type(self, client: AsyncClient) -> None:
        p = (await client.post("/v1/projects/", json={"name": "P"})).json()
        await client.post(
            "/v1/assets/upload",
            data={"project_id": p["id"], "asset_type": "video"},
            files={"file": ("v.mp4", b"x", "video/mp4")},
        )
        await client.post(
            "/v1/assets/upload",
            data={"project_id": p["id"], "asset_type": "json"},
            files={"file": ("d.json", b"{}", "application/json")},
        )
        r = await client.get(f"/v1/assets/?project_id={p['id']}&asset_type=video")
        assert len(r.json()["items"]) == 1
        assert r.json()["items"][0]["type"] == "video"


class TestGetAsset:
    @pytest.mark.asyncio
    async def test_get_returns_asset(self, client: AsyncClient) -> None:
        p = (await client.post("/v1/projects/", json={"name": "P"})).json()
        uploaded = (
            await client.post(
                "/v1/assets/upload",
                data={"project_id": p["id"], "asset_type": "video"},
                files={"file": ("clip.mp4", b"data", "video/mp4")},
            )
        ).json()
        r = await client.get(f"/v1/assets/{uploaded['id']}")
        assert r.status_code == 200
        assert r.json()["id"] == uploaded["id"]

    @pytest.mark.asyncio
    async def test_get_nonexistent_returns_404(self, client: AsyncClient) -> None:
        r = await client.get("/v1/assets/00000000-0000-0000-0000-000000000000")
        assert r.status_code == 404


class TestDeleteAsset:
    @pytest.mark.asyncio
    async def test_delete_returns_204(self, client: AsyncClient) -> None:
        p = (await client.post("/v1/projects/", json={"name": "P"})).json()
        a = (
            await client.post(
                "/v1/assets/upload",
                data={"project_id": p["id"], "asset_type": "video"},
                files={"file": ("del.mp4", b"x", "video/mp4")},
            )
        ).json()
        r = await client.delete(f"/v1/assets/{a['id']}")
        assert r.status_code == 204

    @pytest.mark.asyncio
    async def test_deleted_asset_not_found(self, client: AsyncClient) -> None:
        p = (await client.post("/v1/projects/", json={"name": "P"})).json()
        a = (
            await client.post(
                "/v1/assets/upload",
                data={"project_id": p["id"], "asset_type": "video"},
                files={"file": ("gone.mp4", b"x", "video/mp4")},
            )
        ).json()
        await client.delete(f"/v1/assets/{a['id']}")
        r = await client.get(f"/v1/assets/{a['id']}")
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_nonexistent_returns_404(self, client: AsyncClient) -> None:
        r = await client.delete("/v1/assets/00000000-0000-0000-0000-000000000000")
        assert r.status_code == 404
