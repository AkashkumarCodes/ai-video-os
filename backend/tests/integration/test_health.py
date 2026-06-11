"""Integration tests for health and system endpoints."""

import pytest
from httpx import AsyncClient


class TestRoot:
    @pytest.mark.asyncio
    async def test_root_returns_ok(self, client: AsyncClient) -> None:
        r = await client.get("/")
        assert r.status_code == 200
        assert r.json()["status"] == "ok"

    @pytest.mark.asyncio
    async def test_root_returns_version(self, client: AsyncClient) -> None:
        r = await client.get("/")
        assert "version" in r.json()


class TestHealth:
    @pytest.mark.asyncio
    async def test_health_returns_200(self, client: AsyncClient) -> None:
        r = await client.get("/health")
        assert r.status_code == 200

    @pytest.mark.asyncio
    async def test_health_has_status_field(self, client: AsyncClient) -> None:
        r = await client.get("/health")
        assert r.json()["status"] in ("ok", "degraded")

    @pytest.mark.asyncio
    async def test_health_has_checks(self, client: AsyncClient) -> None:
        data = (await client.get("/health")).json()
        assert "checks" in data
        assert "database" in data["checks"]
        assert "storage" in data["checks"]

    @pytest.mark.asyncio
    async def test_health_has_timestamp(self, client: AsyncClient) -> None:
        data = (await client.get("/health")).json()
        assert "timestamp" in data


class TestSystemInfo:
    @pytest.mark.asyncio
    async def test_system_info_returns_200(self, client: AsyncClient) -> None:
        r = await client.get("/v1/system/info")
        assert r.status_code == 200

    @pytest.mark.asyncio
    async def test_system_info_fields(self, client: AsyncClient) -> None:
        data = (await client.get("/v1/system/info")).json()
        assert "version" in data
        assert "database" in data
        assert "storage" in data
        assert "queue" in data

    @pytest.mark.asyncio
    async def test_system_info_queue_is_idle(self, client: AsyncClient) -> None:
        data = (await client.get("/v1/system/info")).json()
        assert data["queue"] == "idle"
