"""Shared pytest fixtures."""

from collections.abc import AsyncGenerator
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.db.base import Base
from app.db import models  # noqa: F401
from app.db.session import get_db
from app.main import app

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def engine():
    """Create an isolated async sqlite engine."""
    engine = create_async_engine(
        TEST_DATABASE_URL,
        future=True,
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    try:
        yield engine
    finally:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        await engine.dispose()


@pytest_asyncio.fixture
async def session_factory(engine) -> async_sessionmaker[AsyncSession]:
    """Return a session factory bound to the test engine."""
    return async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


@pytest_asyncio.fixture
async def client(session_factory: async_sessionmaker[AsyncSession]) -> AsyncGenerator[AsyncClient, None]:
    """Yield a test client with an overridden database dependency."""

    async def override_get_db():
        async with session_factory() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    limiter_enabled = app.state.limiter.enabled
    app.state.limiter.enabled = False
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://testserver") as async_client:
        yield async_client
    app.dependency_overrides.clear()
    app.state.limiter.enabled = limiter_enabled


@pytest_asyncio.fixture
async def teacher_token(client: AsyncClient) -> str:
    """Create a teacher and return its bearer token."""
    register_payload = {
        "name": "Teacher One",
        "email": "teacher@example.com",
        "password": "StrongPass123",
        "role": "teacher",
    }
    await client.post("/auth/register", json=register_payload)
    response = await client.post(
        "/auth/login",
        json={"email": register_payload["email"], "password": register_payload["password"]},
    )
    return response.json()["access_token"]


@pytest_asyncio.fixture
async def admin_token(client: AsyncClient) -> str:
    """Create an admin user and return its bearer token."""
    register_payload = {
        "name": "Admin One",
        "email": "admin@example.com",
        "password": "StrongPass123",
        "role": "admin",
    }
    await client.post("/auth/register", json=register_payload)
    response = await client.post(
        "/auth/login",
        json={"email": register_payload["email"], "password": register_payload["password"]},
    )
    return response.json()["access_token"]


@pytest.fixture
def active_test_payload() -> dict:
    """Generate a valid test creation payload."""
    now = datetime.now(UTC)
    return {
        "title": "Python Basics",
        "questions_json": [
            {
                "question": "What is 2 + 2?",
                "options": ["3", "4", "5", "6"],
                "answer": 1,
                "topic": "Math",
            },
            {
                "question": "Select the keyword used to define a function.",
                "options": ["class", "def", "let", "func"],
                "answer": 1,
                "topic": "Python",
            },
        ],
        "duration_minutes": 30,
        "active_from": (now - timedelta(minutes=5)).isoformat(),
        "active_until": (now + timedelta(hours=1)).isoformat(),
        "group_id": None,
    }
