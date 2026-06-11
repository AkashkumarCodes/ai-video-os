"""YoutubeCollectorService — fetches real creator channel data via yt-dlp.

This service owns the yt-dlp boundary.  All I/O runs in a thread-pool
executor so the async event loop is never blocked.

No AI.  No Whisper.  No FFmpeg.  Metadata collection only.
"""

from __future__ import annotations

import asyncio
import re
from datetime import datetime, timezone
from functools import partial
from typing import Any

from loguru import logger

from app.services.channel_service import ChannelService


# Maximum videos fetched per channel on a single analysis run.
MAX_VIDEOS = 30

# Content-type URL suffix map
_CONTENT_TYPE_SUFFIX: dict[str, str] = {
    "videos":  "/videos",
    "shorts":  "/shorts",
    "lives":   "/streams",
    "all":     "/videos",   # yt-dlp handles flat listing from channel root OK
}


class YoutubeCollectorError(Exception):
    """Raised when yt-dlp fails in a way the caller should handle."""


# ── Title Intelligence (local, no ML) ────────────────────────────────────────

_CHALLENGE_PATTERNS = re.compile(
    r"\b(challenge|vs\.?|versus|battle|last to|first to|survive|dared|dare)\b",
    re.IGNORECASE,
)
_STORY_PATTERNS = re.compile(
    r"\b(story|i spent|i tried|i bought|days?|hours?|went|found|met|told|confess)\b",
    re.IGNORECASE,
)
_QUESTION_PATTERNS = re.compile(
    r"[?？]|\b(what|who|why|how|when|where|which|would|could|should|did|does|is|are|can|will)\b",
    re.IGNORECASE,
)
_LIST_PATTERNS = re.compile(
    r"\b(\d+\s+(things?|ways?|reasons?|tips?|facts?|tricks?|hacks?|secrets?|methods?|steps?|ideas?|places?))\b",
    re.IGNORECASE,
)
_CURIOSITY_MARKERS = re.compile(
    r"\b(secret|hidden|shocking|surprising|incredible|insane|unbelievable|impossible|never|nobody|"
    r"always|every|most|best|worst|only|revealed|exposed|truth|real|actual)\b",
    re.IGNORECASE,
)
_NUMBERS = re.compile(r"\$[\d,]+|\d[\d,]*\s*(million|billion|k|m|b)?\b", re.IGNORECASE)


def analyze_title(title: str) -> dict:
    """Local title intelligence — pure regex, no ML, no Claude.

    Returns a dict with pattern flags, curiosity_score, and number_presence.
    """
    if not title:
        return {}

    t = title.lower()
    patterns = []
    if _CHALLENGE_PATTERNS.search(t):
        patterns.append("challenge")
    if _STORY_PATTERNS.search(t):
        patterns.append("story")
    if _QUESTION_PATTERNS.search(title):
        patterns.append("question")
    if _LIST_PATTERNS.search(title):
        patterns.append("list")

    curiosity_markers = _CURIOSITY_MARKERS.findall(title)
    curiosity_score = min(10, len(curiosity_markers) * 2 + (2 if "!" in title else 0))

    numbers = _NUMBERS.findall(title)

    return {
        "patterns":        patterns,
        "curiosity_score": curiosity_score,
        "has_number":      bool(numbers),
        "has_question":    bool(_QUESTION_PATTERNS.search(title)),
        "word_count":      len(title.split()),
        "char_count":      len(title),
    }


# ── Service ───────────────────────────────────────────────────────────────────

class YoutubeCollectorService:
    """Drives the full channel analysis lifecycle using yt-dlp."""

    def __init__(self, channel_service: ChannelService) -> None:
        self._ch = channel_service

    # ── Public entry point ────────────────────────────────────────────────────

    async def analyze_channel(
        self,
        channel_id: str,
        url: str,
        *,
        job_id: str | None = None,
        max_videos: int = MAX_VIDEOS,
        video_selection: str = "latest",
        content_type: str = "videos",
    ) -> dict:
        """Run the full analysis pipeline for one channel.

        Args:
            channel_id: UUID of the Channel record.
            url: Full channel URL to fetch.
            job_id: Optional job UUID to link the ChannelAnalysis to.
            max_videos: Maximum videos to collect (default 30).
            video_selection: "latest" | "popular" | "hybrid"
            content_type: "videos" | "shorts" | "lives" | "all"

        Returns:
            Summary dict stored in ChannelAnalysis.raw_result.
        """
        logger.info(
            "YoutubeCollector start channel_id={} url={!r} content_type={} max_videos={}",
            channel_id, url, content_type, max_videos,
        )

        await self._ch.mark_analyzing(channel_id)

        analysis = await self._ch.get_latest_analysis(channel_id)
        if analysis is None or analysis.status not in ("pending",):
            analysis = await self._ch.create_analysis(channel_id, job_id=job_id)

        sort_by = "views" if video_selection == "popular" else "date"

        # Build collection report scaffold
        report: dict[str, Any] = {
            "requested":    max_videos,
            "content_type": content_type,
            "video_selection": video_selection,
            "found":        0,
            "downloaded":   0,
            "stored":       0,
            "failed":       0,
            "success_rate": 0.0,
            "errors":       [],
        }

        try:
            info = await self._fetch_info(
                url, max_videos=max_videos, sort_by=sort_by, content_type=content_type
            )
        except YoutubeCollectorError as exc:
            error = str(exc)
            report["errors"].append(error)
            logger.error("YoutubeCollector fetch failed channel_id={}: {}", channel_id, error)
            await self._ch.fail_analysis(analysis.id, error)
            await self._ch.mark_error(channel_id, error)
            raise

        meta = self._extract_channel_meta(info)
        videos_raw = self._extract_videos(info)
        report["found"] = len(videos_raw)
        report["downloaded"] = len(videos_raw)

        # Apply video_selection ordering
        if video_selection == "popular":
            videos_raw.sort(key=lambda v: v.get("view_count") or 0, reverse=True)
        elif video_selection == "hybrid":
            half = len(videos_raw) // 2
            by_date = videos_raw[:half]
            by_views = sorted(videos_raw[half:], key=lambda v: v.get("view_count") or 0, reverse=True)
            interleaved: list[dict] = []
            for i in range(max(len(by_date), len(by_views))):
                if i < len(by_date):
                    interleaved.append(by_date[i])
                if i < len(by_views):
                    interleaved.append(by_views[i])
            videos_raw = interleaved

        await self._ch.mark_analyzed(
            channel_id,
            name=meta.get("name"),
            handle=meta.get("handle"),
            description=meta.get("description"),
            subscriber_count=meta.get("subscriber_count"),
            video_count=meta.get("video_count"),
        )

        stored = 0
        failed = 0
        for v in videos_raw:
            try:
                # Attach title intelligence before storing
                v["title_intelligence"] = analyze_title(v.get("title") or "")
                await self._ch.store_video(channel_id, **{
                    k: val for k, val in v.items() if k != "title_intelligence"
                })
                stored += 1
            except Exception as exc:
                failed += 1
                err_msg = f"skip video {v.get('platform_video_id')!r}: {exc}"
                report["errors"].append(err_msg)
                logger.warning("YoutubeCollector {}", err_msg)

        report["stored"] = stored
        report["failed"] = failed
        report["success_rate"] = round(stored / max(report["found"], 1) * 100, 1)

        # Compute posting frequency
        dates = sorted(
            [v["published_at"] for v in videos_raw if v.get("published_at")],
            reverse=True,
        )
        posting_freq: float | None = None
        if len(dates) >= 2:
            deltas = [
                (dates[i] - dates[i + 1]).total_seconds() / 86400
                for i in range(len(dates) - 1)
            ]
            posting_freq = sum(deltas) / len(deltas)

        view_counts = [v["view_count"] for v in videos_raw if v.get("view_count") is not None]
        avg_views: float | None = sum(view_counts) / len(view_counts) if view_counts else None

        # Title intelligence aggregate
        title_intel_list = [analyze_title(v.get("title") or "") for v in videos_raw]
        avg_curiosity = (
            sum(t.get("curiosity_score", 0) for t in title_intel_list) / len(title_intel_list)
            if title_intel_list else 0
        )
        pattern_counts: dict[str, int] = {}
        for t in title_intel_list:
            for p in t.get("patterns", []):
                pattern_counts[p] = pattern_counts.get(p, 0) + 1

        raw_result = {
            "channel_meta":    meta,
            "videos_collected": stored,
            "videos_found":    len(videos_raw),
            "video_selection": video_selection,
            "content_type":    content_type,
            "max_videos":      max_videos,
            "collection_report": report,
            "title_intelligence": {
                "avg_curiosity_score": round(avg_curiosity, 1),
                "pattern_distribution": pattern_counts,
                "videos_with_numbers": sum(1 for t in title_intel_list if t.get("has_number")),
                "videos_with_questions": sum(1 for t in title_intel_list if t.get("has_question")),
            },
        }

        await self._ch.complete_analysis(
            analysis.id,
            summary=(
                f"Collected {stored}/{report['found']} {content_type} from "
                f"{meta.get('name') or url}. "
                f"Success rate: {report['success_rate']}%."
            ),
            top_topics=[],
            content_patterns={"title_patterns": pattern_counts},
            posting_frequency_days=posting_freq,
            avg_view_count=avg_views,
            total_videos_analyzed=stored,
            raw_result=raw_result,
            collection_report=report,
            content_type=content_type,
        )

        logger.info(
            "YoutubeCollector done channel_id={} stored={}/{} success_rate={}%",
            channel_id, stored, report["found"], report["success_rate"],
        )
        return raw_result

    # ── yt-dlp boundary ───────────────────────────────────────────────────────

    async def _fetch_info(
        self,
        url: str,
        *,
        max_videos: int,
        sort_by: str = "date",
        content_type: str = "videos",
    ) -> dict:
        loop = asyncio.get_running_loop()
        fn = partial(self._run_ytdlp, url, max_videos, sort_by, content_type)
        try:
            return await loop.run_in_executor(None, fn)
        except YoutubeCollectorError:
            raise
        except Exception as exc:
            raise YoutubeCollectorError(f"Unexpected yt-dlp error: {exc}") from exc

    @staticmethod
    def _run_ytdlp(
        url: str,
        max_videos: int,
        sort_by: str = "date",
        content_type: str = "videos",
    ) -> dict:
        """Synchronous yt-dlp call — runs in a thread.

        Stage 1: flat list from the appropriate tab URL.
        Stage 2: full metadata per video ID.
        """
        try:
            import yt_dlp
        except ImportError as exc:
            raise YoutubeCollectorError("yt-dlp is not installed") from exc

        suffix = _CONTENT_TYPE_SUFFIX.get(content_type, "/videos")
        tab_url = url.rstrip("/") + suffix

        flat_opts: dict[str, Any] = {
            "quiet":        True,
            "no_warnings":  True,
            "extract_flat": True,
            "playlistend":  max_videos,
            "ignoreerrors": True,
            "skip_download": True,
        }
        if sort_by == "views":
            flat_opts["playlistsort"] = "viewcount"

        try:
            with yt_dlp.YoutubeDL(flat_opts) as ydl:
                flat_info = ydl.extract_info(tab_url, download=False)
        except Exception as exc:
            raise YoutubeCollectorError(f"yt-dlp flat fetch error: {exc}") from exc

        if flat_info is None:
            raise YoutubeCollectorError(f"yt-dlp returned no info for URL: {tab_url!r}")

        channel_meta = {k: v for k, v in flat_info.items() if k != "entries"}

        entries_flat = flat_info.get("entries") or []
        video_ids = [e.get("id") for e in entries_flat if e and e.get("id")][:max_videos]

        full_entries: list[dict] = []
        full_opts: dict[str, Any] = {
            "quiet":        True,
            "no_warnings":  True,
            "skip_download": True,
            "ignoreerrors": True,
        }

        with yt_dlp.YoutubeDL(full_opts) as ydl:
            for vid_id in video_ids:
                try:
                    info = ydl.extract_info(
                        f"https://www.youtube.com/watch?v={vid_id}", download=False
                    )
                    if info:
                        full_entries.append(info)
                except Exception:
                    pass

        channel_meta["entries"] = full_entries
        return channel_meta

    # ── Data extractors ───────────────────────────────────────────────────────

    @staticmethod
    def _extract_channel_meta(info: dict) -> dict:
        subs = (
            info.get("channel_follower_count")
            or info.get("subscriber_count")
            or info.get("uploader_follower_count")
        )
        entries = info.get("entries") or []
        return {
            "name":             info.get("channel") or info.get("uploader") or info.get("title"),
            "handle":           info.get("uploader_id") or info.get("channel_id"),
            "description":      info.get("description"),
            "subscriber_count": int(subs) if subs is not None else None,
            "video_count":      info.get("playlist_count") or len(entries),
        }

    @staticmethod
    def _extract_videos(info: dict) -> list[dict]:
        entries = info.get("entries") or []
        videos: list[dict] = []

        for entry in entries:
            if not entry:
                continue
            video_id = entry.get("id")
            if not video_id:
                continue

            title = entry.get("title") or entry.get("fulltitle") or "(untitled)"

            published_at: datetime | None = None
            raw_date = entry.get("upload_date")
            if raw_date and len(raw_date) == 8:
                try:
                    published_at = datetime(
                        int(raw_date[:4]),
                        int(raw_date[4:6]),
                        int(raw_date[6:8]),
                        tzinfo=timezone.utc,
                    )
                except ValueError:
                    pass

            view_count    = entry.get("view_count")
            like_count    = entry.get("like_count")
            comment_count = entry.get("comment_count")
            duration      = entry.get("duration")

            webpage_url = entry.get("webpage_url") or entry.get("url")
            if webpage_url and not webpage_url.startswith("http"):
                webpage_url = f"https://www.youtube.com/watch?v={video_id}"

            thumbnails = entry.get("thumbnails")
            thumbnail  = entry.get("thumbnail") or (thumbnails[0].get("url") if thumbnails else None)

            videos.append({
                "platform_video_id": video_id,
                "title":             title,
                "url":               webpage_url or f"https://www.youtube.com/watch?v={video_id}",
                "description":       entry.get("description"),
                "duration_seconds":  int(duration) if duration is not None else None,
                "view_count":        int(view_count)    if view_count    is not None else None,
                "like_count":        int(like_count)    if like_count    is not None else None,
                "comment_count":     int(comment_count) if comment_count is not None else None,
                "published_at":      published_at,
                "thumbnail_url":     thumbnail,
            })

        return videos
