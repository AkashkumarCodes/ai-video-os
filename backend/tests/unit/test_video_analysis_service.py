"""Unit tests for VideoAnalysisService.

All I/O (yt-dlp, whisper, scenedetect, filesystem) is mocked.
Tests cover extraction logic, rule-based event detection, and storage writes.
"""

from __future__ import annotations

from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.services.video_analysis_service import (
    VideoAnalysisError,
    VideoAnalysisService,
    _dedup_events,
    _event,
)
from app.constants import VideoEventType


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_service(
    transcripts=None, scenes=None, events=None, storage_root=None
):
    t = transcripts or MagicMock()
    s = scenes or MagicMock()
    e = events or MagicMock()
    for repo in (t, s, e):
        for method in ("list_by_video", "delete_by_video", "create", "count"):
            setattr(repo, method, AsyncMock())
    root = storage_root or Path("/tmp/test_storage")
    return VideoAnalysisService(t, s, e, root)


def _seg(start: float, end: float, text: str, confidence: float = 0.9) -> dict:
    return {"start_time": start, "end_time": end, "text": text, "confidence": confidence}


def _scene(index: int, start: float, end: float) -> dict:
    return {"scene_index": index, "start_time": start, "end_time": end, "scene_type": None, "metadata": None}


# ── extract_events — HOOK ─────────────────────────────────────────────────────

class TestExtractEventsHook:
    def test_hook_detected_in_first_30s(self) -> None:
        svc = _make_service()
        segs = [_seg(5.0, 10.0, "Did you know this trick could save you hours?")]
        events = svc.extract_events("v1", segs, [])
        types = [e["event_type"] for e in events]
        assert str(VideoEventType.HOOK) in types

    def test_hook_not_detected_after_30s(self) -> None:
        svc = _make_service()
        segs = [_seg(35.0, 40.0, "Did you know this trick could save you hours?")]
        events = svc.extract_events("v1", segs, [])
        types = [e["event_type"] for e in events]
        assert str(VideoEventType.HOOK) not in types

    def test_hook_timestamp_matches_segment(self) -> None:
        svc = _make_service()
        segs = [_seg(8.5, 12.0, "What if I told you everything is wrong?")]
        events = svc.extract_events("v1", segs, [])
        hook = next(e for e in events if e["event_type"] == str(VideoEventType.HOOK))
        assert hook["timestamp"] == 8.5


# ── extract_events — CTA ──────────────────────────────────────────────────────

class TestExtractEventsCta:
    def test_cta_detected_on_subscribe(self) -> None:
        svc = _make_service()
        segs = [_seg(100.0, 105.0, "Please subscribe and hit the notification bell!")]
        events = svc.extract_events("v1", segs, [])
        types = [e["event_type"] for e in events]
        assert str(VideoEventType.CTA) in types

    def test_cta_confidence_higher_in_second_half(self) -> None:
        svc = _make_service()
        # total_duration = 200 s; CTA at 150 s = second half
        segs = [
            _seg(0.0, 1.0, "hello"),
            _seg(150.0, 155.0, "subscribe to the channel"),
            _seg(199.0, 200.0, "end"),
        ]
        events = svc.extract_events("v1", segs, [])
        cta = next(e for e in events if e["event_type"] == str(VideoEventType.CTA))
        assert cta["confidence"] >= 0.85

    def test_cta_detected_on_link_in_description(self) -> None:
        svc = _make_service()
        segs = [_seg(60.0, 65.0, "Check the link in the description below.")]
        events = svc.extract_events("v1", segs, [])
        types = [e["event_type"] for e in events]
        assert str(VideoEventType.CTA) in types


# ── extract_events — JOKE ─────────────────────────────────────────────────────

class TestExtractEventsJoke:
    def test_joke_detected_on_lol(self) -> None:
        svc = _make_service()
        segs = [_seg(30.0, 35.0, "And then it fell LOL that was hilarious!")]
        events = svc.extract_events("v1", segs, [])
        types = [e["event_type"] for e in events]
        assert str(VideoEventType.JOKE) in types

    def test_joke_not_detected_on_plain_text(self) -> None:
        svc = _make_service()
        segs = [_seg(30.0, 35.0, "This is a serious tutorial about databases.")]
        events = svc.extract_events("v1", segs, [])
        types = [e["event_type"] for e in events]
        assert str(VideoEventType.JOKE) not in types


# ── extract_events — EMOTIONAL_PEAK ──────────────────────────────────────────

class TestExtractEventsEmotionalPeak:
    def test_emotional_peak_on_dense_keywords(self) -> None:
        svc = _make_service()
        segs = [
            _seg(5.0, 10.0, "I was so shocked and amazed and excited and nervous!"),
            _seg(10.0, 15.0, "It was incredible and I was thrilled beyond belief."),
            _seg(15.0, 20.0, "The love and fear I felt was unbelievable wow!"),
        ]
        events = svc.extract_events("v1", segs, [])
        types = [e["event_type"] for e in events]
        assert str(VideoEventType.EMOTIONAL_PEAK) in types

    def test_no_emotional_peak_on_sparse_keywords(self) -> None:
        svc = _make_service()
        segs = [_seg(5.0, 10.0, "This is a calm, measured explanation.")]
        events = svc.extract_events("v1", segs, [])
        types = [e["event_type"] for e in events]
        assert str(VideoEventType.EMOTIONAL_PEAK) not in types


# ── extract_events — PAYOFF ───────────────────────────────────────────────────

class TestExtractEventsPayoff:
    def test_payoff_detected_in_final_20pct(self) -> None:
        svc = _make_service()
        segs = [
            _seg(0.0, 1.0, "intro"),
            _seg(85.0, 90.0, "subscribe to get the download link"),
            _seg(99.0, 100.0, "end"),
        ]
        events = svc.extract_events("v1", segs, [])
        types = [e["event_type"] for e in events]
        assert str(VideoEventType.PAYOFF) in types

    def test_payoff_not_detected_when_no_cta_at_end(self) -> None:
        svc = _make_service()
        segs = [
            _seg(0.0, 1.0, "intro"),
            _seg(85.0, 90.0, "and that is all for today"),
            _seg(99.0, 100.0, "bye"),
        ]
        events = svc.extract_events("v1", segs, [])
        types = [e["event_type"] for e in events]
        assert str(VideoEventType.PAYOFF) not in types


# ── extract_events — CUT / TRANSITION / SURPRISE ──────────────────────────────

class TestExtractEventsSceneBased:
    def test_cut_at_every_scene_boundary(self) -> None:
        svc = _make_service()
        scenes = [_scene(0, 0.0, 5.0), _scene(1, 5.0, 10.0), _scene(2, 10.0, 15.0)]
        events = svc.extract_events("v1", [], scenes)
        cuts = [e for e in events if e["event_type"] == str(VideoEventType.CUT)]
        assert len(cuts) == 2  # scenes 1 and 2 produce CUT

    def test_no_cut_for_first_scene(self) -> None:
        svc = _make_service()
        scenes = [_scene(0, 0.0, 5.0)]
        events = svc.extract_events("v1", [], scenes)
        cuts = [e for e in events if e["event_type"] == str(VideoEventType.CUT)]
        assert cuts == []

    def test_surprise_on_short_scene(self) -> None:
        svc = _make_service()
        scenes = [_scene(0, 0.0, 0.5)]
        events = svc.extract_events("v1", [], scenes)
        types = [e["event_type"] for e in events]
        assert str(VideoEventType.SURPRISE) in types

    def test_no_surprise_on_normal_scene(self) -> None:
        svc = _make_service()
        scenes = [_scene(0, 0.0, 5.0)]
        events = svc.extract_events("v1", [], scenes)
        types = [e["event_type"] for e in events]
        assert str(VideoEventType.SURPRISE) not in types

    def test_transition_on_small_gap(self) -> None:
        svc = _make_service()
        scenes = [_scene(0, 0.0, 5.0), _scene(1, 5.3, 10.0)]
        events = svc.extract_events("v1", [], scenes)
        types = [e["event_type"] for e in events]
        assert str(VideoEventType.TRANSITION) in types

    def test_no_transition_on_large_gap(self) -> None:
        svc = _make_service()
        scenes = [_scene(0, 0.0, 5.0), _scene(1, 6.0, 10.0)]
        events = svc.extract_events("v1", [], scenes)
        types = [e["event_type"] for e in events]
        assert str(VideoEventType.TRANSITION) not in types


# ── extract_events — deduplication ───────────────────────────────────────────

class TestDeduplication:
    def test_dedup_keeps_highest_confidence(self) -> None:
        events = [
            _event("v1", 5.0, VideoEventType.CUT, 0.5),
            _event("v1", 5.5, VideoEventType.CUT, 0.95),
        ]
        result = _dedup_events(events)
        cuts = [e for e in result if e["event_type"] == str(VideoEventType.CUT)]
        assert len(cuts) == 1
        assert cuts[0]["confidence"] == 0.95

    def test_dedup_keeps_different_types(self) -> None:
        events = [
            _event("v1", 5.0, VideoEventType.CUT, 0.9),
            _event("v1", 5.0, VideoEventType.TRANSITION, 0.8),
        ]
        result = _dedup_events(events)
        assert len(result) == 2

    def test_dedup_no_events(self) -> None:
        assert _dedup_events([]) == []


# ── extract_events — empty inputs ─────────────────────────────────────────────

class TestExtractEventsEmpty:
    def test_empty_segments_and_scenes(self) -> None:
        svc = _make_service()
        events = svc.extract_events("v1", [], [])
        assert events == []

    def test_events_sorted_by_timestamp(self) -> None:
        svc = _make_service()
        segs = [
            _seg(80.0, 85.0, "subscribe please"),
            _seg(5.0, 8.0, "What if you could do this?"),
        ]
        scenes = [_scene(0, 0.0, 3.0), _scene(1, 3.0, 6.0)]
        events = svc.extract_events("v1", segs, scenes)
        timestamps = [e["timestamp"] for e in events]
        assert timestamps == sorted(timestamps)


# ── store_analysis ────────────────────────────────────────────────────────────

class TestStoreAnalysis:
    async def test_deletes_existing_before_storing(self) -> None:
        svc = _make_service()
        await svc.store_analysis("v1", [], [], [])
        svc._transcripts.delete_by_video.assert_awaited_once_with("v1")
        svc._scenes.delete_by_video.assert_awaited_once_with("v1")
        svc._events.delete_by_video.assert_awaited_once_with("v1")

    async def test_creates_transcript_rows(self) -> None:
        svc = _make_service()
        segs = [_seg(0.0, 2.0, "hello"), _seg(2.0, 4.0, "world")]
        await svc.store_analysis("v1", segs, [], [])
        assert svc._transcripts.create.await_count == 2

    async def test_creates_scene_rows(self) -> None:
        svc = _make_service()
        scenes = [_scene(0, 0.0, 3.0), _scene(1, 3.0, 6.0)]
        await svc.store_analysis("v1", [], scenes, [])
        assert svc._scenes.create.await_count == 2

    async def test_creates_event_rows(self) -> None:
        svc = _make_service()
        events = [
            _event("v1", 5.0, VideoEventType.CUT, 0.9),
            _event("v1", 10.0, VideoEventType.CTA, 0.8),
        ]
        await svc.store_analysis("v1", [], [], events)
        assert svc._events.create.await_count == 2

    async def test_no_creates_on_empty_data(self) -> None:
        svc = _make_service()
        await svc.store_analysis("v1", [], [], [])
        svc._transcripts.create.assert_not_awaited()
        svc._scenes.create.assert_not_awaited()
        svc._events.create.assert_not_awaited()


# ── _run_download ─────────────────────────────────────────────────────────────

class TestRunDownload:
    def test_raises_on_download_error(self, tmp_path) -> None:
        import yt_dlp
        with patch("yt_dlp.YoutubeDL") as MockYDL:
            instance = MagicMock()
            instance.__enter__ = MagicMock(return_value=instance)
            instance.__exit__ = MagicMock(return_value=False)
            instance.extract_info.side_effect = yt_dlp.utils.DownloadError("403")
            MockYDL.return_value = instance

            with pytest.raises(VideoAnalysisError, match="download error"):
                VideoAnalysisService._run_download("https://youtube.com/watch?v=test", tmp_path)

    def test_raises_when_no_info(self, tmp_path) -> None:
        with patch("yt_dlp.YoutubeDL") as MockYDL:
            instance = MagicMock()
            instance.__enter__ = MagicMock(return_value=instance)
            instance.__exit__ = MagicMock(return_value=False)
            instance.extract_info.return_value = None
            MockYDL.return_value = instance

            with pytest.raises(VideoAnalysisError, match="no info"):
                VideoAnalysisService._run_download("https://youtube.com/watch?v=test", tmp_path)
