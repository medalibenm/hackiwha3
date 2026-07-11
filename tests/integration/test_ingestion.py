import httpx
import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.core.currents_client import CurrentsAPIClient
from app.models.api_usage_log import APIUsageLog
from app.models.enums import APIProviderEnum
from app.models.trend_signal import TrendSignal
from app.services import ingestion_service

# Captured at import time, before any fixture patches the class.
REAL_LATEST_NEWS = CurrentsAPIClient.latest_news

SAMPLE_ARTICLES = [
    {
        "id": "art-1",
        "title": "Bitcoin surges past 100k as investors celebrate",
        "url": "https://example.com/bitcoin-surge",
        "description": "Crypto markets rally worldwide.",
        "published": "2026-07-10 08:00:00 +0000",
    },
    {
        "id": "art-2",
        "title": "New AI wearable detects heart arrhythmia early",
        "url": "https://example.com/ai-wearable",
        "description": "Cardiologists praise the device.",
        "published": "2026-07-10 09:00:00 +0000",
    },
    {
        "id": "art-3",
        "title": "Local bakery wins regional croissant championship",
        "url": "https://example.com/croissant",
        "description": "A delicious upset victory.",
        "published": "2026-07-10 10:00:00 +0000",
    },
]


@pytest.fixture(autouse=True)
def _setup(monkeypatch):
    async def fake_latest_news(self, language="en", category=None):
        return {"news": SAMPLE_ARTICLES}

    monkeypatch.setattr(CurrentsAPIClient, "latest_news", fake_latest_news)
    monkeypatch.setattr(get_settings(), "currents_categories", "technology")
    # Never wire real subscribers inside ingestion tests (would trigger clustering + LLMs).
    monkeypatch.setattr(ingestion_service, "register_all_subscribers", lambda: None)


async def test_first_poll_creates_signals_and_publishes_events(db, recorder):
    recorder.listen("signal.ingested")

    created = await ingestion_service.ingest_latest_news()

    assert created == 3
    signals = (await db.execute(select(TrendSignal))).scalars().all()
    assert len(signals) == 3
    assert {s.external_id for s in signals} == {"art-1", "art-2", "art-3"}
    assert all(s.published_at is not None for s in signals)
    assert len(recorder.events["signal.ingested"]) == 3

    usage = (await db.execute(select(APIUsageLog))).scalars().all()
    assert any(row.provider == APIProviderEnum.CURRENTSAPI for row in usage)


async def test_repoll_creates_no_duplicates_and_no_events(db, recorder):
    await ingestion_service.ingest_latest_news()
    recorder.listen("signal.ingested")

    created_again = await ingestion_service.ingest_latest_news()

    assert created_again == 0
    signals = (await db.execute(select(TrendSignal))).scalars().all()
    assert len(signals) == 3
    assert recorder.events["signal.ingested"] == []


async def test_429_retries_with_backoff_and_succeeds(monkeypatch):
    attempts = {"count": 0}

    def handler(request: httpx.Request) -> httpx.Response:
        attempts["count"] += 1
        if attempts["count"] <= 2:
            return httpx.Response(429, json={"message": "rate limited"})
        return httpx.Response(200, json={"news": SAMPLE_ARTICLES})

    real_async_client = httpx.AsyncClient

    def mocked_client(**kwargs):
        kwargs["transport"] = httpx.MockTransport(handler)
        return real_async_client(**kwargs)

    monkeypatch.setattr("app.core.currents_client.httpx.AsyncClient", mocked_client)

    async def instant_sleep(_seconds):
        return None

    monkeypatch.setattr("app.core.currents_client.asyncio.sleep", instant_sleep)

    # Undo the class-level latest_news mock from _setup for this test:
    # we want the real HTTP path through the mocked transport.
    monkeypatch.setattr(CurrentsAPIClient, "latest_news", REAL_LATEST_NEWS)

    client = CurrentsAPIClient(api_key="test-key")
    payload = await client.latest_news(category="technology")

    assert attempts["count"] == 3
    assert len(payload["news"]) == 3
