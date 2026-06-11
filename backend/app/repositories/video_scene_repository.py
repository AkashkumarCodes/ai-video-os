"""VideoSceneRepository — queries for detected video scenes."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.video_scene import VideoScene
from app.repositories.base_repository import BaseRepository


class VideoSceneRepository(BaseRepository[VideoScene]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(VideoScene, session)

    async def list_by_video(
        self,
        video_id: str,
        *,
        limit: int = 500,
        offset: int = 0,
    ) -> list[VideoScene]:
        """Return all scenes for a video ordered by scene_index."""
        stmt = (
            select(VideoScene)
            .where(VideoScene.video_id == video_id)
            .order_by(VideoScene.scene_index)
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def delete_by_video(self, video_id: str) -> int:
        """Delete all scenes for a video. Returns deleted count."""
        scenes = await self.list_by_video(video_id, limit=10_000)
        for scene in scenes:
            await self._session.delete(scene)
        await self._session.flush()
        return len(scenes)
