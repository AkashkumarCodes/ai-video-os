"""VideoEventRepository — queries for rule-based video events."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.video_event import VideoEvent
from app.repositories.base_repository import BaseRepository


class VideoEventRepository(BaseRepository[VideoEvent]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(VideoEvent, session)

    async def list_by_video(
        self,
        video_id: str,
        *,
        event_type: str | None = None,
        limit: int = 500,
        offset: int = 0,
    ) -> list[VideoEvent]:
        """Return events for a video ordered by timestamp."""
        stmt = select(VideoEvent).where(VideoEvent.video_id == video_id)
        if event_type is not None:
            stmt = stmt.where(VideoEvent.event_type == event_type)
        stmt = stmt.order_by(VideoEvent.timestamp).limit(limit).offset(offset)
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def delete_by_video(self, video_id: str) -> int:
        """Delete all events for a video. Returns deleted count."""
        events = await self.list_by_video(video_id, limit=10_000)
        for event in events:
            await self._session.delete(event)
        await self._session.flush()
        return len(events)
