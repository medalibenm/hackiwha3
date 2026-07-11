import asyncio
import os
from collections import defaultdict

# Must be set before any app module is imported: session.py binds the engine
# to DATABASE_URL at import time, and tests must never touch the dev database.
TEST_DATABASE_URL = "postgresql+asyncpg://trendsync:trendsync@localhost:5433/trendsync_test"
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ.setdefault("JWT_SECRET", "test-secret")
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/1")

import asyncpg
import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

import app.models  # noqa: F401  (register all tables on Base.metadata)
from app.core.ai_resilience import groq_circuit_breaker
from app.database.base import Base
from app.database.session import async_session_factory, engine
from app.events.bus import bus


async def _create_test_database() -> None:
    conn = await asyncpg.connect(
        host="localhost", port=5433, user="trendsync", password="trendsync", database="trendsync"
    )
    try:
        await conn.execute("CREATE DATABASE trendsync_test")
    except asyncpg.DuplicateDatabaseError:
        pass
    finally:
        await conn.close()

    setup_engine = create_async_engine(TEST_DATABASE_URL)
    async with setup_engine.begin() as conn:
        await conn.execute(text("create extension if not exists vector"))
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    await setup_engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def _database():
    asyncio.run(_create_test_database())
    yield


@pytest.fixture(autouse=True)
async def _isolate():
    bus._subscribers = defaultdict(list)
    groq_circuit_breaker.record_success()
    yield
    async with engine.begin() as conn:
        for table in reversed(Base.metadata.sorted_tables):
            await conn.execute(text(f'TRUNCATE TABLE "{table.name}" CASCADE'))
    await engine.dispose()


@pytest.fixture
async def db():
    async with async_session_factory() as session:
        yield session


@pytest.fixture
async def client():
    from main import app

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


class EventRecorder:
    def __init__(self) -> None:
        self.events: dict[str, list[dict]] = defaultdict(list)

    def listen(self, event_name: str) -> None:
        async def _handler(**payload):
            self.events[event_name].append(payload)

        bus.subscribe(event_name, _handler)


@pytest.fixture
def recorder() -> EventRecorder:
    return EventRecorder()
