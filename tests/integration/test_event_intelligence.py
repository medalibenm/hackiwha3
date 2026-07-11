import uuid

import pytest
from agno.run.response import RunResponse
from sqlalchemy import select

from app.core.ai_resilience import run_with_fallback
from app.core.exceptions import AIEngineException
from app.models.api_usage_log import APIUsageLog
from app.models.enums import (
    APIProviderEnum,
    EventStatusEnum,
    SentimentEnum,
    TrendStageEnum,
)
from app.models.trend_signal import TrendSignal
from app.repositories import event_repo
from app.services import event_intelligence_service
from app.services.agents.event_intelligence import EventIntelligenceOutput
from tests.fakes import fake_embed_text

CANNED_OUTPUT = EventIntelligenceOutput(
    summary="Bitcoin broke the 100k barrier amid a global crypto rally.",
    sentiment=SentimentEnum.POSITIVE,
    trend_stage=TrendStageEnum.RISING,
    theme="cryptocurrency market rally",
    ethical_alignment="financial speculation, wealth concentration debates",
    target_audience="retail and institutional investors",
    industry="financial services, cryptocurrency",
    brand_voice="excited, urgent",
)

AXES = ("theme", "ethical_alignment", "target_audience", "industry", "brand_voice")


@pytest.fixture(autouse=True)
def _fake_axis_embeddings(monkeypatch):
    monkeypatch.setattr(event_intelligence_service, "embed_text", fake_embed_text)


async def seed_raw_event_with_signals(db, n_signals: int = 3):
    event = await event_repo.create(
        db,
        {
            "title": "Bitcoin surges past 100k",
            "summary": "",
            "theme": "Bitcoin surges past 100k",
            "theme_embedding": await fake_embed_text("Bitcoin surges past 100k"),
            "ethical_alignment": "",
            "target_audience": "",
            "industry": "",
            "brand_voice": "",
            "status": EventStatusEnum.RAW,
            "source_count": n_signals,
        },
    )
    for i in range(n_signals):
        db.add(
            TrendSignal(
                source="currentsapi",
                external_id=f"ei-{uuid.uuid4()}",
                title=f"Bitcoin surges past 100k — report {i}",
                url=f"https://example.com/btc-{i}",
                raw_payload={"description": f"Coverage piece {i} on the rally."},
                event_id=event.id,
            )
        )
    await db.commit()
    return event


async def test_cluster_produces_verified_event_with_all_axes(db, recorder, monkeypatch):
    calls = {"count": 0}

    async def fake_agent(articles_text: str):
        calls["count"] += 1
        assert "Coverage piece" in articles_text
        return CANNED_OUTPUT

    monkeypatch.setattr(event_intelligence_service, "run_event_intelligence", fake_agent)
    recorder.listen("event.verified")

    event = await seed_raw_event_with_signals(db, n_signals=3)
    result = await event_intelligence_service.verify_and_enrich(db, event.id)

    assert result.status == EventStatusEnum.VERIFIED
    assert result.verified_at is not None
    assert result.summary == CANNED_OUTPUT.summary
    assert result.sentiment == SentimentEnum.POSITIVE
    assert result.trend_stage == TrendStageEnum.RISING
    for axis in AXES:
        assert getattr(result, axis) == getattr(CANNED_OUTPUT, axis)
        assert getattr(result, f"{axis}_embedding") is not None
    assert calls["count"] == 1
    assert recorder.events["event.verified"] == [{"event_id": str(event.id)}]


async def test_reverifying_is_a_noop_without_duplicate_llm_call(db, recorder, monkeypatch):
    calls = {"count": 0}

    async def fake_agent(articles_text: str):
        calls["count"] += 1
        return CANNED_OUTPUT

    monkeypatch.setattr(event_intelligence_service, "run_event_intelligence", fake_agent)
    recorder.listen("event.verified")

    event = await seed_raw_event_with_signals(db)
    await event_intelligence_service.verify_and_enrich(db, event.id)
    await event_intelligence_service.verify_and_enrich(db, event.id)

    assert calls["count"] == 1
    assert len(recorder.events["event.verified"]) == 1


async def test_unstructured_agent_output_raises_and_event_stays_raw(db, monkeypatch):
    async def broken_agent(articles_text: str):
        return '{"summary": "the model returned an unparsed string blob"}'

    monkeypatch.setattr(event_intelligence_service, "run_event_intelligence", broken_agent)

    event = await seed_raw_event_with_signals(db)
    with pytest.raises(AIEngineException):
        await event_intelligence_service.verify_and_enrich(db, event.id)

    await db.refresh(event)
    assert event.status == EventStatusEnum.RAW
    assert event.verified_at is None


async def test_groq_failure_falls_back_to_mistral_and_verifies(db, monkeypatch):
    """Exercises the real run_with_fallback wrapper with a fake agent whose
    Groq incarnation always fails, proving Mistral fallback completes the job
    and both attempts land in api_usage_log."""

    class FakeAgent:
        response_model = EventIntelligenceOutput
        name = "FakeEventIntelligenceAgent"

        def __init__(self, model):
            self.model = model

        async def arun(self, prompt, **kwargs):
            if type(self.model).__name__ == "Groq":
                raise RuntimeError("simulated groq outage")
            return RunResponse(content=CANNED_OUTPUT)

    async def fallback_exercising_agent(articles_text: str):
        response = await run_with_fallback(
            lambda model: FakeAgent(model), articles_text, endpoint="event_intelligence"
        )
        return response.content

    monkeypatch.setattr(
        event_intelligence_service, "run_event_intelligence", fallback_exercising_agent
    )

    event = await seed_raw_event_with_signals(db)
    result = await event_intelligence_service.verify_and_enrich(db, event.id)

    assert result.status == EventStatusEnum.VERIFIED
    usage = (await db.execute(select(APIUsageLog))).scalars().all()
    providers = [row.provider for row in usage if row.endpoint == "event_intelligence"]
    assert APIProviderEnum.GROQ in providers
    assert APIProviderEnum.MISTRAL in providers
