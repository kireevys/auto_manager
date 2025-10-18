"""Pytest configuration and fixtures."""

from collections.abc import AsyncGenerator
from datetime import datetime

import pytest
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from domain.models import Client


@pytest.fixture
async def session_factory() -> AsyncGenerator[async_sessionmaker]:
    """Create async session factory for testing."""
    # Use in-memory SQLite for tests
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    session_factory = async_sessionmaker(bind=engine, expire_on_commit=False)

    # Create tables
    from infrastructure.database import metadata

    async with engine.begin() as conn:
        await conn.run_sync(metadata.create_all)

    yield session_factory

    # Cleanup
    await engine.dispose()


@pytest.fixture
def sample_client() -> Client:
    """Create a sample client for testing."""
    from domain.models import Phone

    return Client(
        first_name="Иван",
        last_name="Иванов",
        middle_name="Иванович",
        phone=Phone("+7 (999) 123-45-67"),
        email="ivan@example.com",
    )


@pytest.fixture
def current_date() -> datetime:
    """Create a current date for testing."""
    return datetime(2024, 3, 1)
