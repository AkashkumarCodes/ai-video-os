"""ChannelVideo repository — list videos for a channel."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.channel_video import ChannelVideo
from app.repositories.base_repository import BaseRepository


class ChannelVideoRepository(BaseRepository[ChannelVideo]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ChannelVideo, session)

    async def list_by_channel(
        self,
        channel_id: str,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ChannelVideo]:
        stmt = (
            select(ChannelVideo)
            .where(ChannelVideo.channel_id == channel_id)
            .order_by(ChannelVideo.published_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())

    async def get_by_platform_id(
        self, channel_id: str, platform_video_id: str
    ) -> ChannelVideo | None:
        stmt = select(ChannelVideo).where(
            ChannelVideo.channel_id == channel_id,
            ChannelVideo.platform_video_id == platform_video_id,
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()
