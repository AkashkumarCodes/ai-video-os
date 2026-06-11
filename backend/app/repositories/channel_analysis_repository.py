"""ChannelAnalysis repository — analysis records per channel."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.channel_analysis import ChannelAnalysis
from app.repositories.base_repository import BaseRepository


class ChannelAnalysisRepository(BaseRepository[ChannelAnalysis]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ChannelAnalysis, session)

    async def get_latest_for_channel(self, channel_id: str) -> ChannelAnalysis | None:
        stmt = (
            select(ChannelAnalysis)
            .where(ChannelAnalysis.channel_id == channel_id)
            .order_by(ChannelAnalysis.created_at.desc())
            .limit(1)
        )
        result = await self._session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_channel(
        self,
        channel_id: str,
        *,
        limit: int = 20,
        offset: int = 0,
    ) -> list[ChannelAnalysis]:
        stmt = (
            select(ChannelAnalysis)
            .where(ChannelAnalysis.channel_id == channel_id)
            .order_by(ChannelAnalysis.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
