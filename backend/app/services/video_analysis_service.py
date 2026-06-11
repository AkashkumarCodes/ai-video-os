"""VideoAnalysisService — download, transcribe, detect scenes, extract rule-based events.

No LLM, no Claude API, no OpenAI. All analysis is rule-based or uses
local open-source tools (faster-whisper, PySceneDetect, yt-dlp).
"""

from __future__ import annotations

import asyncio
import os
import re
import tempfile
from functools import partial
from pathlib import Path
from typing import Any

from loguru import logger

from app.constants import VideoEventType
from app.models.video_event import VideoEvent
from app.models.video_scene import VideoScene
from app.models.video_transcript import VideoTranscript
from app.repositories.video_event_repository import VideoEventRepository
from app.repositories.video_scene_repository import VideoSceneRepository
from app.repositories.video_transcript_repository import VideoTranscriptRepository


class VideoAnalysisError(Exception):
    """Raised when video analysis fails at any step."""


# ── Rule-based event detection keywords ───────────────────────────────────────

_CTA_KEYWORDS = re.compile(
    r"\b(subscribe|like|comment|follow|click|link in (the\s+)?(bio|description)|"
    r"check out|hit the bell|notification|smash the like|join|patreon|"
    r"discount|coupon|promo|use code|sign up|download|get it now)\b",
    re.IGNORECASE,
)

_JOKE_KEYWORDS = re.compile(
    r"\b(haha|lol|funny|joke|hilarious|lmao|rofl|laugh|😂|🤣|jk|just kidding)\b",
    re.IGNORECASE,
)

_EMOTIONAL_KEYWORDS = re.compile(
    r"\b(amazing|incredible|unbelievable|shocked|mind.?blown|wow|"
    r"love|hate|fear|angry|sad|happy|excited|devastated|surprised|"
    r"proud|nervous|scared|anxious|thrilled|heartbroken|furious)\b",
    re.IGNORECASE,
)

_QUESTION_KEYWORDS = re.compile(
    r"\b(what if|did you know|have you ever|can you believe|why does|"
    r"how does|imagine if|would you|guess what)\b",
    re.IGNORECASE,
)


class VideoAnalysisService:
    """Orchestrates video intelligence analysis for a ChannelVideo.

    All heavy work (download, transcription, scene detection) runs in a
    thread executor so the async event loop is never blocked.

    Args:
        transcripts: Repository for VideoTranscript rows.
        scenes: Repository for VideoScene rows.
        events: Repository for VideoEvent rows.
        storage_root: Base path for temporary video downloads.
    """

    def __init__(
        self,
        transcripts: VideoTranscriptRepository,
        scenes: VideoSceneRepository,
        events: VideoEventRepository,
        storage_root: Path,
    ) -> None:
        self._transcripts = transcripts
        self._scenes = scenes
        self._events = events
        self._storage_root = storage_root

    # ── Public API ─────────────────────────────────────────────────────────────

    async def analyse_video(
        self,
        video_id: str,
        url: str,
        *,
        max_duration_seconds: int = 1800,
    ) -> dict[str, Any]:
        """Run the full pipeline: download → transcribe → scenes → events → store.

        Args:
            video_id: ChannelVideo UUID to attach results to.
            url: YouTube (or other platform) video URL.
            max_duration_seconds: Skip download if video exceeds this length.

        Returns:
            Summary dict with counts of stored segments, scenes, and events.
        """
        video_dir = self._storage_root / "videos" / video_id
        video_dir.mkdir(parents=True, exist_ok=True)

        try:
            video_path = await self.download_video(video_id, url, video_dir)
            transcript_segments = await self.extract_transcript(video_id, video_path)
            detected_scenes = await self.detect_scenes(video_id, video_path)
            detected_events = self.extract_events(
                video_id, transcript_segments, detected_scenes
            )
            await self.store_analysis(
                video_id, transcript_segments, detected_scenes, detected_events
            )
        finally:
            # Clean up the downloaded video to save disk space
            _cleanup_dir(video_dir)

        return {
            "video_id": video_id,
            "transcript_segments": len(transcript_segments),
            "scenes": len(detected_scenes),
            "events": len(detected_events),
        }

    async def download_video(
        self,
        video_id: str,
        url: str,
        output_dir: Path,
    ) -> Path:
        """Download a video using yt-dlp (runs in thread executor).

        Returns the path to the downloaded file.
        Raises VideoAnalysisError on failure.
        """
        loop = asyncio.get_running_loop()
        fn = partial(self._run_download, url, output_dir)
        try:
            path = await loop.run_in_executor(None, fn)
        except VideoAnalysisError:
            raise
        except Exception as exc:
            raise VideoAnalysisError(f"download failed: {exc}") from exc
        logger.info("Video downloaded video_id={} path={}", video_id, path)
        return path

    async def extract_transcript(
        self,
        video_id: str,
        video_path: Path,
    ) -> list[dict[str, Any]]:
        """Extract transcript segments using faster-whisper (thread executor).

        Returns list of dicts: {start_time, end_time, text, confidence}.
        Falls back to empty list if faster-whisper is not available.
        """
        loop = asyncio.get_running_loop()
        fn = partial(self._run_whisper, video_path)
        try:
            segments = await loop.run_in_executor(None, fn)
        except ImportError:
            logger.warning("faster-whisper not available; skipping transcription")
            segments = []
        except Exception as exc:
            logger.warning("Transcription failed video_id={}: {}", video_id, exc)
            segments = []
        logger.info(
            "Transcription done video_id={} segments={}", video_id, len(segments)
        )
        return segments

    async def detect_scenes(
        self,
        video_id: str,
        video_path: Path,
    ) -> list[dict[str, Any]]:
        """Detect scene boundaries using PySceneDetect (thread executor).

        Returns list of dicts: {scene_index, start_time, end_time, scene_type}.
        Falls back to empty list if scenedetect is not available.
        """
        loop = asyncio.get_running_loop()
        fn = partial(self._run_scenedetect, video_path)
        try:
            scenes = await loop.run_in_executor(None, fn)
        except ImportError:
            logger.warning("scenedetect not available; skipping scene detection")
            scenes = []
        except Exception as exc:
            logger.warning("Scene detection failed video_id={}: {}", video_id, exc)
            scenes = []
        logger.info("Scenes detected video_id={} count={}", video_id, len(scenes))
        return scenes

    def extract_events(
        self,
        video_id: str,
        transcript_segments: list[dict[str, Any]],
        scenes: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        """Apply rule-based event detection. No LLM, no external API.

        Rules:
        - HOOK: transcript keyword match in first 30 s
        - CTA: CTA keyword match anywhere
        - JOKE: joke keyword match
        - EMOTIONAL_PEAK: high density of emotional keywords in a 30 s window
        - CUT: every scene boundary
        - TRANSITION: scene gap < 0.5 s between consecutive scenes
        - PAYOFF: strong CTA or summary language in final 20% of video
        - SURPRISE: scene with unusually short duration (< 1 s)

        Returns list of dicts: {video_id, timestamp, event_type, confidence, metadata}.
        """
        events: list[dict[str, Any]] = []

        # Determine total duration from last transcript or last scene
        total_duration = 0.0
        if transcript_segments:
            total_duration = max(s["end_time"] for s in transcript_segments)
        if scenes:
            total_duration = max(total_duration, max(s["end_time"] for s in scenes))

        # ── Transcript-based events ────────────────────────────────────────────
        for seg in transcript_segments:
            text = seg.get("text", "")
            t = seg["start_time"]

            # HOOK — attention-grabbing in first 30 s
            if t <= 30.0 and _QUESTION_KEYWORDS.search(text):
                events.append(_event(video_id, t, VideoEventType.HOOK, 0.75, {"text": text[:120]}))

            # CTA
            if _CTA_KEYWORDS.search(text):
                confidence = 0.9 if t > total_duration * 0.5 else 0.7
                events.append(_event(video_id, t, VideoEventType.CTA, confidence, {"text": text[:120]}))

            # JOKE
            if _JOKE_KEYWORDS.search(text):
                events.append(_event(video_id, t, VideoEventType.JOKE, 0.65, {"text": text[:120]}))

        # ── Emotional peak detection (sliding 30 s windows) ───────────────────
        if transcript_segments:
            window = 30.0
            step = 15.0
            t = 0.0
            while t < total_duration:
                window_segs = [
                    s for s in transcript_segments
                    if s["start_time"] >= t and s["start_time"] < t + window
                ]
                combined = " ".join(s["text"] for s in window_segs)
                matches = _EMOTIONAL_KEYWORDS.findall(combined)
                if len(matches) >= 3:
                    events.append(
                        _event(
                            video_id,
                            t,
                            VideoEventType.EMOTIONAL_PEAK,
                            min(0.5 + len(matches) * 0.05, 0.95),
                            {"keyword_count": len(matches), "sample": combined[:120]},
                        )
                    )
                t += step

        # ── PAYOFF — strong closing content in final 20% ──────────────────────
        if total_duration > 0:
            payoff_start = total_duration * 0.8
            payoff_segs = [s for s in transcript_segments if s["start_time"] >= payoff_start]
            payoff_text = " ".join(s["text"] for s in payoff_segs)
            if _CTA_KEYWORDS.search(payoff_text):
                events.append(
                    _event(video_id, payoff_start, VideoEventType.PAYOFF, 0.8, {"text": payoff_text[:200]})
                )

        # ── Scene-based events ─────────────────────────────────────────────────
        for i, scene in enumerate(scenes):
            t = scene["start_time"]

            # CUT at every scene boundary (except the first)
            if i > 0:
                events.append(_event(video_id, t, VideoEventType.CUT, 0.95, {"scene_index": i}))

            # SURPRISE — very short scene (< 1 s)
            duration = scene["end_time"] - scene["start_time"]
            if duration < 1.0:
                events.append(
                    _event(video_id, t, VideoEventType.SURPRISE, 0.7, {"duration": duration, "scene_index": i})
                )

            # TRANSITION — tiny gap between consecutive scenes (< 0.5 s)
            if i > 0:
                gap = scene["start_time"] - scenes[i - 1]["end_time"]
                if 0 < gap < 0.5:
                    events.append(
                        _event(video_id, t, VideoEventType.TRANSITION, 0.8, {"gap_seconds": gap})
                    )

        # Deduplicate: same event_type within 1 s → keep highest confidence
        events = _dedup_events(events)
        events.sort(key=lambda e: e["timestamp"])
        logger.info("Events extracted video_id={} count={}", video_id, len(events))
        return events

    async def store_analysis(
        self,
        video_id: str,
        transcript_segments: list[dict[str, Any]],
        scenes: list[dict[str, Any]],
        events: list[dict[str, Any]],
    ) -> None:
        """Persist transcript segments, scenes, and events — clearing old rows first."""
        # Clear previous analysis for this video
        await self._transcripts.delete_by_video(video_id)
        await self._scenes.delete_by_video(video_id)
        await self._events.delete_by_video(video_id)

        for seg in transcript_segments:
            await self._transcripts.create({
                "video_id": video_id,
                "start_time": seg["start_time"],
                "end_time": seg["end_time"],
                "text": seg["text"],
                "confidence": seg.get("confidence"),
                "speaker": seg.get("speaker"),
            })

        for scene in scenes:
            await self._scenes.create({
                "video_id": video_id,
                "scene_index": scene["scene_index"],
                "start_time": scene["start_time"],
                "end_time": scene["end_time"],
                "scene_type": scene.get("scene_type"),
                "metadata_": scene.get("metadata"),
            })

        for ev in events:
            await self._events.create({
                "video_id": ev["video_id"],
                "timestamp": ev["timestamp"],
                "event_type": ev["event_type"],
                "confidence": ev.get("confidence"),
                "metadata_": ev.get("metadata"),
            })

        logger.info(
            "Analysis stored video_id={} transcripts={} scenes={} events={}",
            video_id,
            len(transcript_segments),
            len(scenes),
            len(events),
        )

    # ── Private sync helpers (run in thread executor) ─────────────────────────

    @staticmethod
    def _run_download(url: str, output_dir: Path) -> Path:
        """Download a video with yt-dlp. Sync — must run in executor."""
        import yt_dlp

        output_template = str(output_dir / "%(id)s.%(ext)s")
        ydl_opts = {
            "outtmpl": output_template,
            "format": "bestvideo[ext=mp4][height<=720]+bestaudio[ext=m4a]/best[ext=mp4][height<=720]/best",
            "quiet": True,
            "no_warnings": True,
            "merge_output_format": "mp4",
        }
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                if info is None:
                    raise VideoAnalysisError("yt-dlp returned no info")
                video_id = info.get("id", "video")
                ext = info.get("ext", "mp4")
                path = output_dir / f"{video_id}.{ext}"
                if not path.exists():
                    # Try .mp4 fallback
                    path = output_dir / f"{video_id}.mp4"
                if not path.exists():
                    # Find any video file in the dir
                    files = list(output_dir.glob("*.*"))
                    if not files:
                        raise VideoAnalysisError("downloaded file not found")
                    path = files[0]
                return path
        except yt_dlp.utils.DownloadError as exc:
            raise VideoAnalysisError(f"download error: {exc}") from exc

    @staticmethod
    def _run_whisper(video_path: Path) -> list[dict[str, Any]]:
        """Transcribe a video using faster-whisper. Sync — must run in executor."""
        from faster_whisper import WhisperModel  # type: ignore[import]

        model = WhisperModel("tiny", device="cpu", compute_type="int8")
        segments_iter, _ = model.transcribe(str(video_path), beam_size=1)
        result = []
        for seg in segments_iter:
            result.append({
                "start_time": seg.start,
                "end_time": seg.end,
                "text": seg.text.strip(),
                "confidence": getattr(seg, "avg_logprob", None),
            })
        return result

    @staticmethod
    def _run_scenedetect(video_path: Path) -> list[dict[str, Any]]:
        """Detect scene cuts using PySceneDetect. Sync — must run in executor."""
        from scenedetect import open_video, SceneManager  # type: ignore[import]
        from scenedetect.detectors import ContentDetector  # type: ignore[import]

        video = open_video(str(video_path))
        scene_manager = SceneManager()
        scene_manager.add_detector(ContentDetector(threshold=27.0))
        scene_manager.detect_scenes(video)
        scene_list = scene_manager.get_scene_list()

        result = []
        for i, (start, end) in enumerate(scene_list):
            result.append({
                "scene_index": i,
                "start_time": start.get_seconds(),
                "end_time": end.get_seconds(),
                "scene_type": None,
                "metadata": None,
            })
        return result


# ── Helpers ────────────────────────────────────────────────────────────────────

def _event(
    video_id: str,
    timestamp: float,
    event_type: VideoEventType,
    confidence: float,
    metadata: dict | None = None,
) -> dict[str, Any]:
    return {
        "video_id": video_id,
        "timestamp": round(timestamp, 3),
        "event_type": str(event_type),
        "confidence": confidence,
        "metadata": metadata,
    }


def _dedup_events(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Deduplicate events: same type within 1 s → keep highest confidence."""
    seen: dict[tuple[str, int], dict[str, Any]] = {}
    for ev in events:
        key = (ev["event_type"], int(ev["timestamp"]))
        existing = seen.get(key)
        if existing is None or ev.get("confidence", 0) > existing.get("confidence", 0):
            seen[key] = ev
    return list(seen.values())


def _cleanup_dir(path: Path) -> None:
    """Remove all files inside a directory without deleting the directory."""
    try:
        for f in path.iterdir():
            if f.is_file():
                f.unlink(missing_ok=True)
    except Exception as exc:
        logger.warning("Failed to clean up video dir {}: {}", path, exc)
