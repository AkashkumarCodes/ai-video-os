"""ChannelService — channel submission, status transitions, and analysis wiring."""

from __future__ import annotations

from pathlib import Path

from loguru import logger

from app.constants import EventType, JobStatus, JobType
from app.models.channel import Channel
from app.models.channel_analysis import ChannelAnalysis
from app.models.channel_video import ChannelVideo
from app.repositories.channel_repository import ChannelRepository
from app.repositories.channel_analysis_repository import ChannelAnalysisRepository
from app.repositories.channel_video_repository import ChannelVideoRepository
from app.repositories.system_event_repository import SystemEventRepository
from app.repositories.video_transcript_repository import VideoTranscriptRepository
from app.repositories.video_scene_repository import VideoSceneRepository
from app.repositories.video_event_repository import VideoEventRepository


class ChannelService:
    """Manages channel submission and the analysis lifecycle."""

    def __init__(
        self,
        channels: ChannelRepository,
        videos: ChannelVideoRepository,
        analyses: ChannelAnalysisRepository,
        events: SystemEventRepository,
        transcripts: VideoTranscriptRepository | None = None,
        scenes: VideoSceneRepository | None = None,
        video_events: VideoEventRepository | None = None,
    ) -> None:
        self._channels = channels
        self._videos = videos
        self._analyses = analyses
        self._events = events
        self._transcripts = transcripts
        self._scenes = scenes
        self._video_events = video_events

    # ── Queries ────────────────────────────────────────────────────────────────

    async def get(self, channel_id: str) -> Channel | None:
        return await self._channels.get(channel_id)

    async def get_by_url(self, url: str) -> Channel | None:
        return await self._channels.get_by_url(url)

    async def list(
        self,
        *,
        status: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Channel]:
        if status:
            return await self._channels.list_by_status(status, limit=limit, offset=offset)
        return await self._channels.list(limit=limit, offset=offset)

    async def count(self, *, status: str | None = None) -> int:
        if status:
            return await self._channels.count(status=status)
        return await self._channels.count()

    async def get_latest_analysis(self, channel_id: str) -> ChannelAnalysis | None:
        return await self._analyses.get_latest_for_channel(channel_id)

    async def list_videos(
        self,
        channel_id: str,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ChannelVideo]:
        return await self._videos.list_by_channel(channel_id, limit=limit, offset=offset)

    # ── Mutations ──────────────────────────────────────────────────────────────

    async def submit(
        self,
        url: str,
        *,
        platform: str = "youtube",
    ) -> Channel:
        """Submit a channel URL for analysis.

        Returns the existing channel record if the URL was already submitted,
        so the caller can re-queue analysis without creating duplicates.

        Args:
            url: Full channel URL.
            platform: Platform identifier (default: youtube).

        Returns:
            Channel instance (new or existing).
        """
        existing = await self._channels.get_by_url(url)
        if existing is not None:
            logger.info("Channel already exists id={} url={!r}", existing.id, url)
            return existing

        channel = await self._channels.create({
            "url": url,
            "platform": platform,
            "status": "pending",
        })
        await self._events.record(
            EventType.CHANNEL_ANALYSIS_STARTED,
            entity_type="channel",
            entity_id=channel.id,
            data={"url": url, "platform": platform},
        )
        logger.info("Channel submitted id={} url={!r}", channel.id, url)
        return channel

    async def mark_analyzing(self, channel_id: str) -> Channel:
        """Transition channel to 'analyzing' state."""
        channel = await self._channels.update(channel_id, {"status": "analyzing"})
        if channel is None:
            raise ValueError(f"Channel {channel_id!r} not found")
        return channel

    async def mark_analyzed(
        self,
        channel_id: str,
        *,
        name: str | None = None,
        handle: str | None = None,
        description: str | None = None,
        subscriber_count: int | None = None,
        video_count: int | None = None,
    ) -> Channel:
        """Transition channel to 'analyzed' and update discovered metadata."""
        update: dict = {"status": "analyzed"}
        if name is not None:
            update["name"] = name
        if handle is not None:
            update["handle"] = handle
        if description is not None:
            update["description"] = description
        if subscriber_count is not None:
            update["subscriber_count"] = subscriber_count
        if video_count is not None:
            update["video_count"] = video_count
        channel = await self._channels.update(channel_id, update)
        if channel is None:
            raise ValueError(f"Channel {channel_id!r} not found")
        logger.info("Channel analyzed id={}", channel_id)
        return channel

    async def mark_error(self, channel_id: str, error: str) -> Channel:
        """Transition channel to 'error' state."""
        channel = await self._channels.update(
            channel_id, {"status": "error"}
        )
        if channel is None:
            raise ValueError(f"Channel {channel_id!r} not found")
        logger.warning("Channel error id={} error={!r}", channel_id, error)
        return channel

    async def create_analysis(
        self,
        channel_id: str,
        *,
        job_id: str | None = None,
    ) -> ChannelAnalysis:
        """Create a pending ChannelAnalysis record linked to a job."""
        analysis = await self._analyses.create({
            "channel_id": channel_id,
            "job_id": job_id,
            "status": "pending",
            "total_videos_analyzed": 0,
        })
        return analysis

    async def complete_analysis(
        self,
        analysis_id: str,
        *,
        summary: str,
        top_topics: list | None = None,
        content_patterns: dict | None = None,
        posting_frequency_days: float | None = None,
        avg_view_count: float | None = None,
        total_videos_analyzed: int = 0,
        raw_result: dict | None = None,
        collection_report: dict | None = None,
        content_type: str | None = None,
    ) -> ChannelAnalysis:
        """Populate and mark an analysis as completed."""
        update: dict = {
            "status": "completed",
            "summary": summary,
            "total_videos_analyzed": total_videos_analyzed,
        }
        if top_topics is not None:
            update["top_topics"] = top_topics
        if content_patterns is not None:
            update["content_patterns"] = content_patterns
        if posting_frequency_days is not None:
            update["posting_frequency_days"] = posting_frequency_days
        if avg_view_count is not None:
            update["avg_view_count"] = avg_view_count
        if raw_result is not None:
            update["raw_result"] = raw_result
        if collection_report is not None:
            update["collection_report"] = collection_report
        if content_type is not None:
            update["content_type"] = content_type

        analysis = await self._analyses.update(analysis_id, update)
        if analysis is None:
            raise ValueError(f"ChannelAnalysis {analysis_id!r} not found")
        return analysis

    async def fail_analysis(self, analysis_id: str, error: str) -> ChannelAnalysis:
        """Mark an analysis as errored."""
        analysis = await self._analyses.update(
            analysis_id, {"status": "error", "error_message": error}
        )
        if analysis is None:
            raise ValueError(f"ChannelAnalysis {analysis_id!r} not found")
        return analysis

    async def store_video(
        self,
        channel_id: str,
        *,
        platform_video_id: str,
        title: str,
        url: str,
        description: str | None = None,
        duration_seconds: int | None = None,
        view_count: int | None = None,
        like_count: int | None = None,
        comment_count: int | None = None,
        published_at: object | None = None,
        thumbnail_url: str | None = None,
    ) -> ChannelVideo:
        """Upsert a single video record.

        Existing records are updated in place; new records are created.

        Args:
            channel_id: Parent channel UUID.
            platform_video_id: Platform-native video ID (e.g. YouTube video ID).
            title: Video title.
            url: Full video URL.
            description: Optional description text.
            duration_seconds: Duration in seconds.
            view_count: View count at scrape time.
            like_count: Like count at scrape time.
            comment_count: Comment count at scrape time.
            published_at: Original publish datetime (timezone-aware).
            thumbnail_url: Thumbnail image URL.

        Returns:
            The created or updated ChannelVideo instance.
        """
        existing = await self._videos.get_by_platform_id(channel_id, platform_video_id)
        data: dict = {
            "channel_id": channel_id,
            "platform_video_id": platform_video_id,
            "title": title,
            "url": url,
        }
        if description is not None:
            data["description"] = description
        if duration_seconds is not None:
            data["duration_seconds"] = duration_seconds
        if view_count is not None:
            data["view_count"] = view_count
        if like_count is not None:
            data["like_count"] = like_count
        if comment_count is not None:
            data["comment_count"] = comment_count
        if published_at is not None:
            data["published_at"] = published_at
        if thumbnail_url is not None:
            data["thumbnail_url"] = thumbnail_url

        if existing is not None:
            video = await self._videos.update(existing.id, data)
            return video  # type: ignore[return-value]
        return await self._videos.create(data)

    async def delete_channel(
        self,
        channel_id: str,
        *,
        storage_root: Path | None = None,
    ) -> dict:
        """Delete a channel and all related records + storage files.

        Returns a report dict with deleted counts per table and files.
        """
        channel = await self._channels.get(channel_id)
        if channel is None:
            raise ValueError(f"Channel {channel_id!r} not found")

        videos = await self._videos.list_by_channel(channel_id, limit=10_000)
        video_ids = [v.id for v in videos]

        transcripts_deleted = 0
        scenes_deleted = 0
        events_deleted = 0

        for vid_id in video_ids:
            if self._transcripts:
                transcripts_deleted += await self._transcripts.delete_by_video(vid_id)
            if self._scenes:
                scenes_deleted += await self._scenes.delete_by_video(vid_id)
            if self._video_events:
                events_deleted += await self._video_events.delete_by_video(vid_id)

        videos_deleted = len(videos)
        for v in videos:
            await self._videos.delete(v.id)

        analyses = await self._analyses.list_by_channel(channel_id, limit=10_000)
        analyses_deleted = len(analyses)
        for a in analyses:
            await self._analyses.delete(a.id)

        files_deleted = 0
        if storage_root is not None:
            channel_dir = storage_root / "channels" / channel_id
            if channel_dir.exists():
                import shutil
                for f in channel_dir.rglob("*"):
                    if f.is_file():
                        files_deleted += 1
                shutil.rmtree(channel_dir, ignore_errors=True)

        await self._channels.delete(channel_id)

        report = {
            "channel_id": channel_id,
            "videos_deleted": videos_deleted,
            "transcripts_deleted": transcripts_deleted,
            "scenes_deleted": scenes_deleted,
            "events_deleted": events_deleted,
            "analyses_deleted": analyses_deleted,
            "files_deleted": files_deleted,
        }
        logger.info("Channel deleted {}", report)
        return report

    async def reanalyze(
        self,
        channel_id: str,
        *,
        job_id: str | None = None,
    ) -> ChannelAnalysis:
        """Reset channel status to pending and create a fresh analysis record."""
        channel = await self._channels.get(channel_id)
        if channel is None:
            raise ValueError(f"Channel {channel_id!r} not found")
        await self._channels.update(channel_id, {"status": "pending"})
        analysis = await self.create_analysis(channel_id, job_id=job_id)
        logger.info("Channel reanalyze queued channel_id={}", channel_id)
        return analysis
