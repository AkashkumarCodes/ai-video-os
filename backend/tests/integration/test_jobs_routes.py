"""Integration tests for /v1/jobs routes."""

import pytest
from httpx import AsyncClient


class TestCreateJob:
    @pytest.mark.asyncio
    async def test_create_returns_201(self, client: AsyncClient) -> None:
        r = await client.post("/v1/jobs/", json={"type": "analyze_channel"})
        assert r.status_code == 201

    @pytest.mark.asyncio
    async def test_create_returns_pending_status(self, client: AsyncClient) -> None:
        r = await client.post("/v1/jobs/", json={"type": "analyze_channel"})
        assert r.json()["status"] == "pending"

    @pytest.mark.asyncio
    async def test_create_stores_type(self, client: AsyncClient) -> None:
        r = await client.post("/v1/jobs/", json={"type": "generate_ideas"})
        assert r.json()["type"] == "generate_ideas"

    @pytest.mark.asyncio
    async def test_create_with_project_id(self, client: AsyncClient) -> None:
        p = (await client.post("/v1/projects/", json={"name": "P"})).json()
        r = await client.post(
            "/v1/jobs/", json={"type": "analyze_channel", "project_id": p["id"]}
        )
        assert r.json()["project_id"] == p["id"]

    @pytest.mark.asyncio
    async def test_create_with_payload(self, client: AsyncClient) -> None:
        r = await client.post(
            "/v1/jobs/",
            json={"type": "analyze_channel", "payload": {"url": "https://yt.com/c/x"}},
        )
        assert r.json()["payload"] == {"url": "https://yt.com/c/x"}

    @pytest.mark.asyncio
    async def test_create_missing_type_returns_422(self, client: AsyncClient) -> None:
        r = await client.post("/v1/jobs/", json={})
        assert r.status_code == 422

    @pytest.mark.asyncio
    async def test_create_with_priority(self, client: AsyncClient) -> None:
        r = await client.post("/v1/jobs/", json={"type": "analyze_channel", "priority": 5})
        assert r.json()["priority"] == 5


class TestListJobs:
    @pytest.mark.asyncio
    async def test_list_empty_initially(self, client: AsyncClient) -> None:
        r = await client.get("/v1/jobs/")
        assert r.status_code == 200
        assert r.json()["items"] == []

    @pytest.mark.asyncio
    async def test_list_returns_created_jobs(self, client: AsyncClient) -> None:
        await client.post("/v1/jobs/", json={"type": "analyze_channel"})
        await client.post("/v1/jobs/", json={"type": "generate_ideas"})
        r = await client.get("/v1/jobs/")
        assert r.json()["total"] == 2

    @pytest.mark.asyncio
    async def test_list_filter_by_status(self, client: AsyncClient) -> None:
        await client.post("/v1/jobs/", json={"type": "analyze_channel"})
        r = await client.get("/v1/jobs/?status=pending")
        items = r.json()["items"]
        assert all(j["status"] == "pending" for j in items)

    @pytest.mark.asyncio
    async def test_list_filter_by_project(self, client: AsyncClient) -> None:
        p = (await client.post("/v1/projects/", json={"name": "P"})).json()
        await client.post(
            "/v1/jobs/", json={"type": "analyze_channel", "project_id": p["id"]}
        )
        await client.post("/v1/jobs/", json={"type": "generate_ideas"})
        r = await client.get(f"/v1/jobs/?project_id={p['id']}")
        assert len(r.json()["items"]) == 1


class TestGetJob:
    @pytest.mark.asyncio
    async def test_get_returns_job_with_logs(self, client: AsyncClient) -> None:
        j = (await client.post("/v1/jobs/", json={"type": "analyze_channel"})).json()
        r = await client.get(f"/v1/jobs/{j['id']}")
        assert r.status_code == 200
        assert r.json()["id"] == j["id"]
        assert "logs" in r.json()

    @pytest.mark.asyncio
    async def test_get_logs_initially_empty(self, client: AsyncClient) -> None:
        j = (await client.post("/v1/jobs/", json={"type": "analyze_channel"})).json()
        r = await client.get(f"/v1/jobs/{j['id']}")
        assert r.json()["logs"] == []

    @pytest.mark.asyncio
    async def test_get_nonexistent_returns_404(self, client: AsyncClient) -> None:
        r = await client.get("/v1/jobs/00000000-0000-0000-0000-000000000000")
        assert r.status_code == 404


class TestRetryJob:
    @pytest.mark.asyncio
    async def test_retry_failed_job(self, client: AsyncClient) -> None:
        # Create job via service directly to simulate failure
        j = (await client.post("/v1/jobs/", json={"type": "analyze_channel"})).json()
        # We can't mark failed via HTTP in this phase (no worker), so we verify
        # that retrying a pending job returns 422 (not retryable)
        r = await client.post(f"/v1/jobs/{j['id']}/retry")
        assert r.status_code == 422

    @pytest.mark.asyncio
    async def test_retry_nonexistent_job_returns_404(self, client: AsyncClient) -> None:
        r = await client.post("/v1/jobs/00000000-0000-0000-0000-000000000000/retry")
        assert r.status_code == 404
