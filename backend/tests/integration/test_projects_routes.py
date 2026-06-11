"""Integration tests for /v1/projects routes."""

import pytest
from httpx import AsyncClient


class TestCreateProject:
    @pytest.mark.asyncio
    async def test_create_returns_201(self, client: AsyncClient) -> None:
        r = await client.post("/v1/projects/", json={"name": "My Project"})
        assert r.status_code == 201

    @pytest.mark.asyncio
    async def test_create_returns_project_with_id(self, client: AsyncClient) -> None:
        r = await client.post("/v1/projects/", json={"name": "P"})
        data = r.json()
        assert "id" in data
        assert len(data["id"]) == 36

    @pytest.mark.asyncio
    async def test_create_stores_name(self, client: AsyncClient) -> None:
        r = await client.post("/v1/projects/", json={"name": "Named"})
        assert r.json()["name"] == "Named"

    @pytest.mark.asyncio
    async def test_create_default_status_is_draft(self, client: AsyncClient) -> None:
        r = await client.post("/v1/projects/", json={"name": "Draft"})
        assert r.json()["status"] == "draft"

    @pytest.mark.asyncio
    async def test_create_with_description(self, client: AsyncClient) -> None:
        r = await client.post(
            "/v1/projects/", json={"name": "P", "description": "A description"}
        )
        assert r.json()["description"] == "A description"

    @pytest.mark.asyncio
    async def test_create_empty_name_returns_422(self, client: AsyncClient) -> None:
        r = await client.post("/v1/projects/", json={"name": ""})
        assert r.status_code == 422

    @pytest.mark.asyncio
    async def test_create_missing_name_returns_422(self, client: AsyncClient) -> None:
        r = await client.post("/v1/projects/", json={})
        assert r.status_code == 422


class TestListProjects:
    @pytest.mark.asyncio
    async def test_list_empty_initially(self, client: AsyncClient) -> None:
        r = await client.get("/v1/projects/")
        assert r.status_code == 200
        assert r.json()["items"] == []
        assert r.json()["total"] == 0

    @pytest.mark.asyncio
    async def test_list_returns_created_projects(self, client: AsyncClient) -> None:
        await client.post("/v1/projects/", json={"name": "A"})
        await client.post("/v1/projects/", json={"name": "B"})
        r = await client.get("/v1/projects/")
        assert r.json()["total"] == 2

    @pytest.mark.asyncio
    async def test_list_pagination(self, client: AsyncClient) -> None:
        for i in range(5):
            await client.post("/v1/projects/", json={"name": f"P{i}"})
        r = await client.get("/v1/projects/?limit=3&offset=0")
        assert len(r.json()["items"]) == 3

    @pytest.mark.asyncio
    async def test_list_filter_by_status(self, client: AsyncClient) -> None:
        await client.post("/v1/projects/", json={"name": "D", "status": "draft"})
        await client.post("/v1/projects/", json={"name": "A", "status": "active"})
        r = await client.get("/v1/projects/?status_filter=draft")
        assert all(p["status"] == "draft" for p in r.json()["items"])


class TestGetProject:
    @pytest.mark.asyncio
    async def test_get_returns_project(self, client: AsyncClient) -> None:
        created = (await client.post("/v1/projects/", json={"name": "Find Me"})).json()
        r = await client.get(f"/v1/projects/{created['id']}")
        assert r.status_code == 200
        assert r.json()["id"] == created["id"]

    @pytest.mark.asyncio
    async def test_get_nonexistent_returns_404(self, client: AsyncClient) -> None:
        r = await client.get("/v1/projects/00000000-0000-0000-0000-000000000000")
        assert r.status_code == 404


class TestUpdateProject:
    @pytest.mark.asyncio
    async def test_update_name(self, client: AsyncClient) -> None:
        p = (await client.post("/v1/projects/", json={"name": "Old"})).json()
        r = await client.patch(f"/v1/projects/{p['id']}", json={"name": "New"})
        assert r.status_code == 200
        assert r.json()["name"] == "New"

    @pytest.mark.asyncio
    async def test_update_status(self, client: AsyncClient) -> None:
        p = (await client.post("/v1/projects/", json={"name": "P"})).json()
        r = await client.patch(f"/v1/projects/{p['id']}", json={"status": "active"})
        assert r.json()["status"] == "active"

    @pytest.mark.asyncio
    async def test_update_nonexistent_returns_404(self, client: AsyncClient) -> None:
        r = await client.patch(
            "/v1/projects/00000000-0000-0000-0000-000000000000", json={"name": "X"}
        )
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_update_empty_name_returns_422(self, client: AsyncClient) -> None:
        p = (await client.post("/v1/projects/", json={"name": "P"})).json()
        r = await client.patch(f"/v1/projects/{p['id']}", json={"name": ""})
        assert r.status_code == 422


class TestDeleteProject:
    @pytest.mark.asyncio
    async def test_delete_returns_204(self, client: AsyncClient) -> None:
        p = (await client.post("/v1/projects/", json={"name": "Gone"})).json()
        r = await client.delete(f"/v1/projects/{p['id']}")
        assert r.status_code == 204

    @pytest.mark.asyncio
    async def test_deleted_project_not_found(self, client: AsyncClient) -> None:
        p = (await client.post("/v1/projects/", json={"name": "Gone"})).json()
        await client.delete(f"/v1/projects/{p['id']}")
        r = await client.get(f"/v1/projects/{p['id']}")
        assert r.status_code == 404

    @pytest.mark.asyncio
    async def test_delete_nonexistent_returns_404(self, client: AsyncClient) -> None:
        r = await client.delete("/v1/projects/00000000-0000-0000-0000-000000000000")
        assert r.status_code == 404
