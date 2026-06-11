"""VideoTranscriptRepository — queries for video transcript segments."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.video_transcript import VideoTranscript
from app.repositories.base_repository import BaseRepository


class VideoTranscriptRepository(BaseRepository[VideoTranscript]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(VideoTranscript, session)

    async def list_by_video(
        self,
        video_id: str,
        *,
        limit: int = 500,
        offset: int = 0,
    ) -> list[VideoTranscript]:
        """Return all transcript segments for a video ordered by start_time."""
        stmt = (
            select(VideoTranscript)
            .where(VideoTranscript.video_id == video_id)
            .order_by(VideoTranscript.start_time)
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def delete_by_video(self, video_id: str) -> int:
        """Delete all transcript segments for a video. Returns deleted count."""
        segments = await self.list_by_video(video_id, limit=10_000)
        for seg in segments:
            await self._session.delete(seg)
        await self._session.flush()
        return len(segments)
