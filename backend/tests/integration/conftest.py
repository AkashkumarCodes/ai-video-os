"""Shared fixtures for integration tests — full ASGI app with overridden registry."""

from pathlib import Path
from typing import AsyncGenerator

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from main import create_app
from app.models import Base
from app.registry import create_registry, get_registry
from app.repositories import ChannelRepository, ChannelVideoRepository


# ── In-memory database ────────────────────────────────────────────────────────

@pytest_asyncio.fixture()
async def db_engine():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", echo=False)
    async with engine.begin() as conn:
        await conn.execute(text("PRAGMA foreign_keys = ON"))
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture()
async def session(db_engine) -> AsyncGenerator[AsyncSession, None]:
    factory = async_sessionmaker(bind=db_engine, expire_on_commit=False)
    async with factory() as s:
        yield s
        await s.rollback()


# ── Temporary storage ─────────────────────────────────────────────────────────

@pytest.fixture()
def storage_root(tmp_path: Path) -> Path:
    root = tmp_path / "storage"
    root.mkdir()
    return root


# ── ASGI test client ──────────────────────────────────────────────────────────

@pytest_asyncio.fixture()
async def client(session: AsyncSession, storage_root: Path) -> AsyncGenerator[AsyncClient, None]:
    """AsyncClient wired to an in-memory DB and tmp storage.

    get_registry is overridden so every request uses the test session —
    writes from one request are visible to the next within the same test.
    """
    app = create_app()

    def _override_registry() -> object:
        return create_registry(session, storage_root=storage_root)

    app.dependency_overrides[get_registry] = _override_registry

    async with AsyncClient(
        transport=ASGITransport(app=app),  # type: ignore[arg-type]
        base_url="http://test",
    ) as c:
        yield c


# ── seeded_video_id ───────────────────────────────────────────────────────────

@pytest_asyncio.fixture()
async def seeded_video_id(session: AsyncSession) -> str:
    """Insert a ChannelVideo row and return its id for video route tests."""
    import uuid
    channel_repo = ChannelRepository(session)
    video_repo = ChannelVideoRepository(session)

    channel = await channel_repo.create({
        "id": str(uuid.uuid4()),
        "url": "https://www.youtube.com/@seed_channel",
        "platform": "youtube",
        "status": "analyzed",
    })
    await session.flush()

    video = await video_repo.create({
        "id": str(uuid.uuid4()),
        "channel_id": channel.id,
        "platform_video_id": "seed_vid_001",
        "title": "Seed Video",
        "url": "https://www.youtube.com/watch?v=seed_vid_001",
    })
    await session.flush()
    return video.id
