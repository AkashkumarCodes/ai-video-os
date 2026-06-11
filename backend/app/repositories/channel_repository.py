"""Channel repository — CRUD + status/platform filtering."""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.channel import Channel
from app.repositories.base_repository import BaseRepository


class ChannelRepository(BaseRepository[Channel]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Channel, session)

    async def get_by_url(self, url: str) -> Channel | None:
        result = await self._session.execute(
            select(Channel).where(Channel.url == url)
        )
        return result.scalar_one_or_none()

    async def list_by_status(
        self,
        status: str,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Channel]:
        stmt = (
            select(Channel)
            .where(Channel.status == status)
            .order_by(Channel.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self._session.execute(stmt)
        return list(result.scalars().all())
