"""
Async database engine, session factory, and FastAPI dependency.

Provides:
  - engine        async SQLAlchemy engine (SQLite via aiosqlite)
  - AsyncSession  session type alias
  - get_db()      FastAPI dependency yielding a session per request
  - init_db()     called at startup to create tables if they do not exist
"""

from collections.abc import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.config import DB_URL

# ── Engine ────────────────────────────────────────────────────────────────────
# echo=False in production; set DB_ECHO=true in .env for SQL tracing.
import os

_echo: bool = os.environ.get("DB_ECHO", "").strip().lower() == "true"

engine = create_async_engine(
    DB_URL,
    echo=_echo,
    # SQLite requires this pragma to enforce foreign keys at runtime.
    connect_args={"check_same_thread": False},
)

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
    """Yield a database session for the duration of a single request.

    Commits on clean exit; rolls back and re-raises on any exception.
    Usage in routes::

        @router.get("/items")
        async def list_items(db: AsyncSession = Depends(get_db)):
            ...

    Yields:
        AsyncSession scoped to the current request.

    Raises:
        Any exception raised inside the route handler after rolling back.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# ── Table creation ────────────────────────────────────────────────────────────
async def init_db() -> None:
    """Create all tables that do not yet exist.

    Called once during application startup (lifespan).  In production,
    Alembic migrations are the authoritative schema manager; this function
    is a convenient fallback for fresh installs and test environments.
    """
    # Import all models so Base.metadata knows about every table.
    import app.models  # noqa: F401

    from app.models.base import Base

    async with engine.begin() as conn:
        # Enable foreign key enforcement for this connection.
        await conn.execute(
            __import__("sqlalchemy").text("PRAGMA foreign_keys = ON")
        )
        await conn.run_sync(Base.metadata.create_all)
