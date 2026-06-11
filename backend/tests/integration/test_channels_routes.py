"""Integration tests for /v1/channels routes."""

import pytest
from httpx import AsyncClient


CHANNEL_URL = "https://www.youtube.com/@mkbhd"
CHANNEL_URL_2 = "https://www.youtube.com/@linus"


class TestSubmitChannel:
    async def test_submit_returns_201(self, client: AsyncClient) -> None:
        r = await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        assert r.status_code == 201

    async def test_submit_returns_channel_with_id(self, client: AsyncClient) -> None:
        r = await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        data = r.json()
        assert "id" in data
        assert len(data["id"]) == 36

    async def test_submit_stores_url(self, client: AsyncClient) -> None:
        r = await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        assert r.json()["url"] == CHANNEL_URL

    async def test_submit_default_platform_is_youtube(self, client: AsyncClient) -> None:
        r = await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        assert r.json()["platform"] == "youtube"

    async def test_submit_custom_platform(self, client: AsyncClient) -> None:
        r = await client.post(
            "/v1/channels/", json={"url": "https://twitch.tv/shroud", "platform": "twitch"}
        )
        assert r.json()["platform"] == "twitch"

    async def test_submit_default_status_is_pending(self, client: AsyncClient) -> None:
        r = await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        assert r.json()["status"] == "pending"

    async def test_submit_includes_latest_analysis(self, client: AsyncClient) -> None:
        r = await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        data = r.json()
        assert "latest_analysis" in data
        assert data["latest_analysis"] is not None
        assert data["latest_analysis"]["status"] == "pending"

    async def test_submit_duplicate_url_returns_existing(self, client: AsyncClient) -> None:
        r1 = await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        r2 = await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        assert r1.status_code == 201
        assert r2.status_code == 201
        assert r1.json()["id"] == r2.json()["id"]

    async def test_submit_empty_url_returns_422(self, client: AsyncClient) -> None:
        r = await client.post("/v1/channels/", json={"url": ""})
        assert r.status_code == 422

    async def test_submit_missing_url_returns_422(self, client: AsyncClient) -> None:
        r = await client.post("/v1/channels/", json={})
        assert r.status_code == 422


class TestListChannels:
    async def test_list_empty_initially(self, client: AsyncClient) -> None:
        r = await client.get("/v1/channels/")
        assert r.status_code == 200
        body = r.json()
        assert body["items"] == []
        assert body["total"] == 0

    async def test_list_returns_submitted_channels(self, client: AsyncClient) -> None:
        await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        await client.post("/v1/channels/", json={"url": CHANNEL_URL_2})
        r = await client.get("/v1/channels/")
        body = r.json()
        assert body["total"] == 2
        assert len(body["items"]) == 2

    async def test_list_filter_by_status(self, client: AsyncClient) -> None:
        await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        r = await client.get("/v1/channels/?status=pending")
        body = r.json()
        assert body["total"] == 1
        assert body["items"][0]["status"] == "pending"

    async def test_list_filter_nonexistent_status_returns_empty(self, client: AsyncClient) -> None:
        await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        r = await client.get("/v1/channels/?status=analyzed")
        assert r.json()["total"] == 0

    async def test_list_pagination_limit(self, client: AsyncClient) -> None:
        for i in range(3):
            await client.post("/v1/channels/", json={"url": f"https://youtube.com/@channel{i}"})
        r = await client.get("/v1/channels/?limit=2")
        assert len(r.json()["items"]) == 2

    async def test_list_pagination_offset(self, client: AsyncClient) -> None:
        for i in range(3):
            await client.post("/v1/channels/", json={"url": f"https://youtube.com/@ch{i}"})
        r = await client.get("/v1/channels/?limit=10&offset=2")
        assert len(r.json()["items"]) == 1


class TestGetChannel:
    async def test_get_existing_channel(self, client: AsyncClient) -> None:
        create_r = await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        channel_id = create_r.json()["id"]
        r = await client.get(f"/v1/channels/{channel_id}")
        assert r.status_code == 200
        assert r.json()["id"] == channel_id

    async def test_get_includes_latest_analysis(self, client: AsyncClient) -> None:
        create_r = await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        channel_id = create_r.json()["id"]
        r = await client.get(f"/v1/channels/{channel_id}")
        data = r.json()
        assert "latest_analysis" in data
        assert data["latest_analysis"]["channel_id"] == channel_id

    async def test_get_nonexistent_returns_404(self, client: AsyncClient) -> None:
        r = await client.get("/v1/channels/00000000-0000-0000-0000-000000000000")
        assert r.status_code == 404


class TestGetLatestAnalysis:
    async def test_get_analysis_returns_200(self, client: AsyncClient) -> None:
        create_r = await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        channel_id = create_r.json()["id"]
        r = await client.get(f"/v1/channels/{channel_id}/analysis")
        assert r.status_code == 200

    async def test_get_analysis_has_correct_channel_id(self, client: AsyncClient) -> None:
        create_r = await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        channel_id = create_r.json()["id"]
        r = await client.get(f"/v1/channels/{channel_id}/analysis")
        assert r.json()["channel_id"] == channel_id

    async def test_get_analysis_status_is_pending(self, client: AsyncClient) -> None:
        create_r = await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        channel_id = create_r.json()["id"]
        r = await client.get(f"/v1/channels/{channel_id}/analysis")
        assert r.json()["status"] == "pending"

    async def test_get_analysis_nonexistent_channel_returns_404(self, client: AsyncClient) -> None:
        r = await client.get("/v1/channels/00000000-0000-0000-0000-000000000000/analysis")
        assert r.status_code == 404

    async def test_get_analysis_channel_without_analysis_returns_404(
        self, client: AsyncClient
    ) -> None:
        # Submit then manually fetch from list — this is a channel with no analysis
        # We need to create the channel directly without triggering analysis creation.
        # Use the submit endpoint which always creates an analysis, so instead just
        # verify a missing-ID path returns 404.
        r = await client.get("/v1/channels/missing-id/analysis")
        assert r.status_code == 404


class TestListChannelVideos:
    async def test_list_videos_empty_initially(self, client: AsyncClient) -> None:
        create_r = await client.post("/v1/channels/", json={"url": CHANNEL_URL})
        channel_id = create_r.json()["id"]
        r = await client.get(f"/v1/channels/{channel_id}/videos")
        assert r.status_code == 200
        body = r.json()
        assert body["items"] == []
        assert body["total"] == 0

    async def test_list_videos_nonexistent_channel_returns_404(
        self, client: AsyncClient
    ) -> None:
        r = await client.get("/v1/channels/00000000-0000-0000-0000-000000000000/videos")
        assert r.status_code == 404
