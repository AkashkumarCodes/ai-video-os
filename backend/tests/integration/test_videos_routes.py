"""Integration tests for /v1/videos routes."""

from __future__ import annotations

import pytest
from httpx import AsyncClient


# ── Helpers ───────────────────────────────────────────────────────────────────

async def _create_channel_and_video(client: AsyncClient) -> tuple[str, str]:
    """Submit a channel and return (channel_id, video_id)."""
    r = await client.post("/v1/channels/", json={"url": "https://www.youtube.com/@test_vi"})
    assert r.status_code == 201
    channel_id = r.json()["id"]

    # Directly seed a video via the DB by using the internal API
    # (There's no public POST /v1/videos endpoint; videos are created by the worker.)
    # We use the channel detail endpoint to get video_id once seeded by conftest.
    return channel_id, ""


# ── GET /v1/videos/{id}/transcript ────────────────────────────────────────────

class TestGetTranscript:
    async def test_returns_404_for_unknown_video(self, client: AsyncClient) -> None:
        r = await client.get("/v1/videos/nonexistent-id/transcript")
        assert r.status_code == 404

    async def test_returns_empty_transcript_for_new_video(
        self, client: AsyncClient, seeded_video_id: str
    ) -> None:
        r = await client.get(f"/v1/videos/{seeded_video_id}/transcript")
        assert r.status_code == 200
        data = r.json()
        assert "segments" in data
        assert "total" in data
        assert isinstance(data["segments"], list)

    async def test_transcript_total_matches_segments(
        self, client: AsyncClient, seeded_video_id: str
    ) -> None:
        r = await client.get(f"/v1/videos/{seeded_video_id}/transcript")
        data = r.json()
        assert data["total"] == len(data["segments"])


# ── GET /v1/videos/{id}/scenes ────────────────────────────────────────────────

class TestGetScenes:
    async def test_returns_404_for_unknown_video(self, client: AsyncClient) -> None:
        r = await client.get("/v1/videos/nonexistent-id/scenes")
        assert r.status_code == 404

    async def test_returns_empty_scenes_for_new_video(
        self, client: AsyncClient, seeded_video_id: str
    ) -> None:
        r = await client.get(f"/v1/videos/{seeded_video_id}/scenes")
        assert r.status_code == 200
        data = r.json()
        assert "items" in data
        assert "total" in data
        assert isinstance(data["items"], list)

    async def test_scenes_total_matches_items(
        self, client: AsyncClient, seeded_video_id: str
    ) -> None:
        r = await client.get(f"/v1/videos/{seeded_video_id}/scenes")
        data = r.json()
        assert data["total"] == len(data["items"])


# ── GET /v1/videos/{id}/events ────────────────────────────────────────────────

class TestGetEvents:
    async def test_returns_404_for_unknown_video(self, client: AsyncClient) -> None:
        r = await client.get("/v1/videos/nonexistent-id/events")
        assert r.status_code == 404

    async def test_returns_empty_events_for_new_video(
        self, client: AsyncClient, seeded_video_id: str
    ) -> None:
        r = await client.get(f"/v1/videos/{seeded_video_id}/events")
        assert r.status_code == 200
        data = r.json()
        assert "items" in data
        assert "total" in data

    async def test_event_type_filter_accepted(
        self, client: AsyncClient, seeded_video_id: str
    ) -> None:
        r = await client.get(f"/v1/videos/{seeded_video_id}/events?event_type=CUT")
        assert r.status_code == 200

    async def test_events_total_matches_items(
        self, client: AsyncClient, seeded_video_id: str
    ) -> None:
        r = await client.get(f"/v1/videos/{seeded_video_id}/events")
        data = r.json()
        assert data["total"] == len(data["items"])


# ── POST /v1/videos/{id}/analyse ─────────────────────────────────────────────

class TestTriggerAnalysis:
    async def test_returns_404_for_unknown_video(self, client: AsyncClient) -> None:
        r = await client.post("/v1/videos/nonexistent-id/analyse")
        assert r.status_code == 404

    async def test_returns_202_for_known_video(
        self, client: AsyncClient, seeded_video_id: str
    ) -> None:
        r = await client.post(f"/v1/videos/{seeded_video_id}/analyse")
        assert r.status_code == 202

    async def test_response_contains_job_id(
        self, client: AsyncClient, seeded_video_id: str
    ) -> None:
        r = await client.post(f"/v1/videos/{seeded_video_id}/analyse")
        data = r.json()
        assert "job_id" in data
        assert len(data["job_id"]) == 36

    async def test_response_contains_video_id(
        self, client: AsyncClient, seeded_video_id: str
    ) -> None:
        r = await client.post(f"/v1/videos/{seeded_video_id}/analyse")
        data = r.json()
        assert data["video_id"] == seeded_video_id
