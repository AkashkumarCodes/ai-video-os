"""Unit tests for YoutubeCollectorService.

All yt-dlp I/O is mocked so no network calls are made.
Tests cover extraction logic, error handling, and DB writes.
"""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.youtube_collector_service import (
    YoutubeCollectorError,
    YoutubeCollectorService,
)


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_service(channel_service=None):
    ch = channel_service or MagicMock()
    # Make all async methods return awaitable results by default
    for method in [
        "mark_analyzing", "mark_analyzed", "mark_error",
        "get_latest_analysis", "create_analysis",
        "complete_analysis", "fail_analysis", "store_video",
    ]:
        setattr(ch, method, AsyncMock())
    return YoutubeCollectorService(ch)


def _make_yt_info(*, entries=None, channel="Test Channel", uploader_id="@test",
                  description="A channel", subscriber_count=1000, playlist_count=5):
    return {
        "channel": channel,
        "uploader_id": uploader_id,
        "description": description,
        "channel_follower_count": subscriber_count,
        "playlist_count": playlist_count,
        "entries": entries or [],
    }


def _make_entry(video_id="abc123", title="Test Video", upload_date="20240101",
                view_count=5000, like_count=100, duration=600,
                webpage_url="https://youtube.com/watch?v=abc123"):
    return {
        "id": video_id,
        "title": title,
        "upload_date": upload_date,
        "view_count": view_count,
        "like_count": like_count,
        "duration": duration,
        "webpage_url": webpage_url,
        "thumbnail": f"https://i.ytimg.com/vi/{video_id}/default.jpg",
        "description": "A video description",
    }


# ── _extract_channel_meta ─────────────────────────────────────────────────────

class TestExtractChannelMeta:
    def test_extracts_name(self) -> None:
        info = _make_yt_info(channel="MKBHD")
        meta = YoutubeCollectorService._extract_channel_meta(info)
        assert meta["name"] == "MKBHD"

    def test_extracts_handle(self) -> None:
        info = _make_yt_info(uploader_id="@mkbhd")
        meta = YoutubeCollectorService._extract_channel_meta(info)
        assert meta["handle"] == "@mkbhd"

    def test_extracts_description(self) -> None:
        info = _make_yt_info(description="Tech reviews")
        meta = YoutubeCollectorService._extract_channel_meta(info)
        assert meta["description"] == "Tech reviews"

    def test_extracts_subscriber_count(self) -> None:
        info = _make_yt_info(subscriber_count=5_000_000)
        meta = YoutubeCollectorService._extract_channel_meta(info)
        assert meta["subscriber_count"] == 5_000_000

    def test_subscriber_count_none_when_missing(self) -> None:
        info = {"channel": "X", "entries": []}
        meta = YoutubeCollectorService._extract_channel_meta(info)
        assert meta["subscriber_count"] is None

    def test_video_count_from_playlist_count(self) -> None:
        info = _make_yt_info(playlist_count=42, entries=[])
        meta = YoutubeCollectorService._extract_channel_meta(info)
        assert meta["video_count"] == 42

    def test_video_count_falls_back_to_entries_length(self) -> None:
        info = {"channel": "X", "entries": [_make_entry(), _make_entry(video_id="v2")]}
        meta = YoutubeCollectorService._extract_channel_meta(info)
        assert meta["video_count"] == 2

    def test_name_falls_back_to_uploader(self) -> None:
        info = {"uploader": "Fallback", "uploader_id": "@fb", "entries": []}
        meta = YoutubeCollectorService._extract_channel_meta(info)
        assert meta["name"] == "Fallback"

    def test_name_falls_back_to_title(self) -> None:
        info = {"title": "Title Only", "entries": []}
        meta = YoutubeCollectorService._extract_channel_meta(info)
        assert meta["name"] == "Title Only"


# ── _extract_videos ───────────────────────────────────────────────────────────

class TestExtractVideos:
    def test_extracts_video_id(self) -> None:
        info = _make_yt_info(entries=[_make_entry(video_id="xyz")])
        videos = YoutubeCollectorService._extract_videos(info)
        assert len(videos) == 1
        assert videos[0]["platform_video_id"] == "xyz"

    def test_extracts_title(self) -> None:
        info = _make_yt_info(entries=[_make_entry(title="My Video")])
        videos = YoutubeCollectorService._extract_videos(info)
        assert videos[0]["title"] == "My Video"

    def test_extracts_view_count(self) -> None:
        info = _make_yt_info(entries=[_make_entry(view_count=99_000)])
        videos = YoutubeCollectorService._extract_videos(info)
        assert videos[0]["view_count"] == 99_000

    def test_extracts_duration(self) -> None:
        info = _make_yt_info(entries=[_make_entry(duration=360)])
        videos = YoutubeCollectorService._extract_videos(info)
        assert videos[0]["duration_seconds"] == 360

    def test_parses_upload_date(self) -> None:
        info = _make_yt_info(entries=[_make_entry(upload_date="20230615")])
        videos = YoutubeCollectorService._extract_videos(info)
        dt = videos[0]["published_at"]
        assert isinstance(dt, datetime)
        assert dt.year == 2023
        assert dt.month == 6
        assert dt.day == 15

    def test_invalid_upload_date_yields_none(self) -> None:
        entry = _make_entry()
        entry["upload_date"] = "BADDATE"
        info = _make_yt_info(entries=[entry])
        videos = YoutubeCollectorService._extract_videos(info)
        assert videos[0]["published_at"] is None

    def test_skips_entries_with_no_id(self) -> None:
        entry = {"title": "No ID"}
        info = _make_yt_info(entries=[entry])
        videos = YoutubeCollectorService._extract_videos(info)
        assert videos == []

    def test_skips_none_entries(self) -> None:
        info = _make_yt_info(entries=[None, _make_entry()])
        videos = YoutubeCollectorService._extract_videos(info)
        assert len(videos) == 1

    def test_empty_entries(self) -> None:
        info = _make_yt_info(entries=[])
        videos = YoutubeCollectorService._extract_videos(info)
        assert videos == []

    def test_constructs_fallback_url(self) -> None:
        entry = _make_entry(video_id="testid")
        entry.pop("webpage_url", None)
        info = _make_yt_info(entries=[entry])
        videos = YoutubeCollectorService._extract_videos(info)
        assert "testid" in videos[0]["url"]

    def test_multiple_entries(self) -> None:
        entries = [_make_entry(video_id=f"v{i}") for i in range(5)]
        info = _make_yt_info(entries=entries)
        videos = YoutubeCollectorService._extract_videos(info)
        assert len(videos) == 5


# ── _run_ytdlp ────────────────────────────────────────────────────────────────

class TestRunYtdlp:
    def test_raises_on_none_info(self) -> None:
        with patch("yt_dlp.YoutubeDL") as MockYDL:
            instance = MagicMock()
            instance.__enter__ = MagicMock(return_value=instance)
            instance.__exit__ = MagicMock(return_value=False)
            instance.extract_info.return_value = None
            MockYDL.return_value = instance

            with pytest.raises(YoutubeCollectorError, match="no info"):
                YoutubeCollectorService._run_ytdlp("https://youtube.com/@test", 30)

    def test_raises_on_download_error(self) -> None:
        import yt_dlp

        with patch("yt_dlp.YoutubeDL") as MockYDL:
            instance = MagicMock()
            instance.__enter__ = MagicMock(return_value=instance)
            instance.__exit__ = MagicMock(return_value=False)
            instance.extract_info.side_effect = yt_dlp.utils.DownloadError("404")
            MockYDL.return_value = instance

            with pytest.raises(YoutubeCollectorError, match="download error"):
                YoutubeCollectorService._run_ytdlp("https://youtube.com/@test", 30)

    def test_returns_info_on_success(self) -> None:
        fake_info = _make_yt_info()
        with patch("yt_dlp.YoutubeDL") as MockYDL:
            instance = MagicMock()
            instance.__enter__ = MagicMock(return_value=instance)
            instance.__exit__ = MagicMock(return_value=False)
            instance.extract_info.return_value = fake_info
            MockYDL.return_value = instance

            result = YoutubeCollectorService._run_ytdlp("https://youtube.com/@test", 30)
            assert result is fake_info


# ── analyze_channel ───────────────────────────────────────────────────────────

class TestAnalyzeChannel:
    def _make_analysis_stub(self, status="pending"):
        m = MagicMock()
        m.id = "analysis-uuid"
        m.status = status
        return m

    async def test_calls_mark_analyzing(self) -> None:
        svc = _make_service()
        svc._ch.get_latest_analysis.return_value = self._make_analysis_stub()

        fake_info = _make_yt_info(entries=[_make_entry()])
        with patch.object(YoutubeCollectorService, "_fetch_info", AsyncMock(return_value=fake_info)):
            await svc.analyze_channel("ch-1", "https://youtube.com/@test")

        svc._ch.mark_analyzing.assert_awaited_once_with("ch-1")

    async def test_calls_mark_analyzed_on_success(self) -> None:
        svc = _make_service()
        svc._ch.get_latest_analysis.return_value = self._make_analysis_stub()

        fake_info = _make_yt_info(entries=[_make_entry()])
        with patch.object(YoutubeCollectorService, "_fetch_info", AsyncMock(return_value=fake_info)):
            await svc.analyze_channel("ch-1", "https://youtube.com/@test")

        svc._ch.mark_analyzed.assert_awaited_once()

    async def test_calls_complete_analysis_on_success(self) -> None:
        svc = _make_service()
        svc._ch.get_latest_analysis.return_value = self._make_analysis_stub()

        fake_info = _make_yt_info(entries=[_make_entry()])
        with patch.object(YoutubeCollectorService, "_fetch_info", AsyncMock(return_value=fake_info)):
            await svc.analyze_channel("ch-1", "https://youtube.com/@test")

        svc._ch.complete_analysis.assert_awaited_once()

    async def test_fail_analysis_called_on_fetch_error(self) -> None:
        svc = _make_service()
        svc._ch.get_latest_analysis.return_value = self._make_analysis_stub()

        with patch.object(
            YoutubeCollectorService,
            "_fetch_info",
            AsyncMock(side_effect=YoutubeCollectorError("network fail")),
        ):
            with pytest.raises(YoutubeCollectorError):
                await svc.analyze_channel("ch-1", "https://youtube.com/@test")

        svc._ch.fail_analysis.assert_awaited_once()
        svc._ch.mark_error.assert_awaited_once()

    async def test_returns_raw_result_dict(self) -> None:
        svc = _make_service()
        svc._ch.get_latest_analysis.return_value = self._make_analysis_stub()

        fake_info = _make_yt_info(entries=[_make_entry()])
        with patch.object(YoutubeCollectorService, "_fetch_info", AsyncMock(return_value=fake_info)):
            result = await svc.analyze_channel("ch-1", "https://youtube.com/@test")

        assert "videos_collected" in result
        assert "channel_meta" in result

    async def test_creates_analysis_when_none_exists(self) -> None:
        svc = _make_service()
        svc._ch.get_latest_analysis.return_value = None

        stub = self._make_analysis_stub()
        svc._ch.create_analysis.return_value = stub

        fake_info = _make_yt_info(entries=[])
        with patch.object(YoutubeCollectorService, "_fetch_info", AsyncMock(return_value=fake_info)):
            await svc.analyze_channel("ch-1", "https://youtube.com/@test", job_id="j-1")

        svc._ch.create_analysis.assert_awaited_once_with("ch-1", job_id="j-1")

    async def test_stores_videos(self) -> None:
        svc = _make_service()
        svc._ch.get_latest_analysis.return_value = self._make_analysis_stub()

        entries = [_make_entry(video_id=f"v{i}") for i in range(3)]
        fake_info = _make_yt_info(entries=entries)
        with patch.object(YoutubeCollectorService, "_fetch_info", AsyncMock(return_value=fake_info)):
            await svc.analyze_channel("ch-1", "https://youtube.com/@test")

        assert svc._ch.store_video.await_count == 3
