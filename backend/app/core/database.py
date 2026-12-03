"""Async SQLAlchemy 2.0 database engine and session lifecycle."""

from __future__ import annotations

from collections.abc import AsyncIterator
from pathlib import Path

from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base class for all SQLAlchemy ORM models."""


def _ensure_sqlite_dir(database_url: str) -> None:
    """Create parent directory for local SQLite file databases if needed."""
    if not database_url.startswith("sqlite"):
        return
    if ":memory:" in database_url:
        return
    # Extract path after sqlite+aiosqlite:///
    prefix = ":///"
    if prefix in database_url:
        raw_path = database_url.split(prefix, 1)[1]
        db_path = Path(raw_path)
        db_path.parent.mkdir(parents=True, exist_ok=True)


class DatabaseManager:
    """Manages async engine, session factory, and schema initialization."""

    def __init__(self, database_url: str) -> None:
        _ensure_sqlite_dir(database_url)
        connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
        self.engine: AsyncEngine = create_async_engine(
            database_url,
            echo=False,
            future=True,
            connect_args=connect_args,
        )
        self.session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
            bind=self.engine,
            class_=AsyncSession,
            expire_on_commit=False,
            autoflush=False,
        )

    async def create_tables(self) -> None:
        """Create all database tables if they do not exist."""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def dispose(self) -> None:
        """Close the database connection pool."""
        await self.engine.dispose()

    async def get_session(self) -> AsyncIterator[AsyncSession]:
        """Yield an async database session."""
        async with self.session_factory() as session:
            yield session
