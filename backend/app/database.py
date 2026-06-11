"""
Async database engine, session factory, and FastAPI dependency.

Provides:
  - engine        async SQLAlchemy engine (SQLite via aiosqlite)
  - AsyncSession  session type alias
  - get_db()      FastAPI dependency yielding a session per request
  - init_db()     called at startup to create tables if they do not exist
"""

from collections.abc import AsyncGenerator

from sqlalchemy import event, text
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import DB_URL

# ── Engine ────────────────────────────────────────────────────────────────────
import os

_echo: bool = os.environ.get("DB_ECHO", "").strip().lower() == "true"

engine = create_async_engine(
    DB_URL,
    echo=_echo,
    connect_args={"check_same_thread": False, "timeout": 30},
)

# Apply WAL mode + busy_timeout + foreign_keys on EVERY new connection.
# This is the correct way — init_db() only runs once on startup but SQLite
# PRAGMAs are per-connection, so every connection the pool creates needs them.
@event.listens_for(engine.sync_engine, "connect")
def _set_sqlite_pragmas(dbapi_conn, connection_record):
    cursor = dbapi_conn.cursor()
    cursor.execute("PRAGMA journal_mode=WAL")
    cursor.execute("PRAGMA busy_timeout=30000")
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.execute("PRAGMA synchronous=NORMAL")  # safe with WAL, faster
    cursor.close()


# ── Session factory ───────────────────────────────────────────────────────────
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=True,
    autocommit=False,
)


# ── FastAPI dependency ────────────────────────────────────────────────────────
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Yield a database session for the duration of a single request."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# ── Table creation ────────────────────────────────────────────────────────────
async def init_db() -> None:
    """Create all tables that do not yet exist."""
    import app.models  # noqa: F401

    from app.models.base import Base

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
