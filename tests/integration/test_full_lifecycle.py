"""Feature 11 — end-to-end smoke tests of the full event-driven pipeline.

Every scenario drives the system exclusively through app/events/bus.py (a
signal.ingested / brand.onboarded publish, or an HTTP call) — never by
calling a service function directly for the pipeline stages themselves.
The only mocked layer is the AI provider boundary (Agent.arun + embed_text):
we fake responses deterministically so the tests are fast and offline, while
the real run_with_fallback, circuit breaker, and event bus fan-out all run
unmodified.
"""

import importlib
from datetime import datetime, timedelta, timezone

import pytest
from agno.agent import Agent
from agno.run.response import RunResponse
from sqlalchemy import select

from app.core.config import get_settings
from app.events.bus import bus
from app.events.registry import SUBSCRIBER_MODULES
from app.models.api_usage_log import APIUsageLog
from app.models.campaign_recommendation import CampaignRecommendation
from app.models.enums import APIProviderEnum, EventStatusEnum, RiskLevelEnum
from app.models.opportunity import Opportunity
from app.models.platform_event import PlatformEvent
from app.models.risk_assessment import RiskAssessment
from app.repositories import event_repo, trend_signal_repo
from app.schemas.brand import BrandCreate
from app.services import brand_service, clustering_service, event_intelligence_service
from app.services.agents.creative_assistant import CreativeAssistantOutput
from app.services.agents.event_intelligence import EventIntelligenceOutput
from app.services.agents.matchmaking import MatchmakingOutput
from app.services.agents.risk_assessment import RiskAssessmentOutput
from app.services.event_retention_service import _archive_stale_events
from tests.fakes import fake_embed_text, fake_embedding
from tests.helpers import auth_headers, login_and_get_token, make_brand_with_owner

ALIGNED_TEXT = "sustainable outdoor hiking gear for eco conscious adventurers"
OTHER_ALIGNED_TEXT = "downtown boutique coffee roastery for city professionals"
UNRELATED_TEXT = "luxury downtown nightlife cocktail lounge experience"

CANNED_OUTPUTS = {
    EventIntelligenceOutput: EventIntelligenceOutput(
        summary="A trend clearly about " + ALIGNED_TEXT,
        sentiment="POSITIVE",
        trend_stage="RISING",
        theme=ALIGNED_TEXT,
        ethical_alignment=ALIGNED_TEXT,
        target_audience=ALIGNED_TEXT,
        industry=ALIGNED_TEXT,
        brand_voice=ALIGNED_TEXT,
    ),
    MatchmakingOutput: MatchmakingOutput(
        relevance_score=0.9,
        confidence_score=0.85,
        match_reasoning={
            "theme": "aligned",
            "ethical_alignment": "aligned",
            "target_audience": "aligned",
            "industry": "aligned",
            "brand_voice": "aligned",
        },
    ),
    RiskAssessmentOutput: RiskAssessmentOutput(
        risk_level=RiskLevelEnum.LOW, risk_factors=[], recommendation="Safe to proceed."
    ),
    CreativeAssistantOutput: CreativeAssistantOutput(
        concepts=["concept"], content_ideas=["idea"], ad_angles=["angle"], cta="Act now"
    ),
}


@pytest.fixture
def groq_should_fail():
    """A mutable flag tests can flip to force every Groq attempt to fail,
    exercising the real Mistral-fallback path."""
    return {"value": False}


@pytest.fixture(autouse=True)
def _wire_full_pipeline():
    """Subscribes every real handler in the event catalog, exactly like
    register_all_subscribers() would — but bypassing its process-global
    `_registered` guard, which would otherwise silently no-op here since
    conftest wipes bus._subscribers between tests without resetting that
    flag."""
    for module_path in SUBSCRIBER_MODULES:
        importlib.import_module(module_path).register(bus)


@pytest.fixture(autouse=True)
def _fake_ai_layer(monkeypatch, groq_should_fail):
    monkeypatch.setattr(brand_service, "embed_text", fake_embed_text)
    monkeypatch.setattr(clustering_service, "embed_text", fake_embed_text)
    monkeypatch.setattr(event_intelligence_service, "embed_text", fake_embed_text)

    async def fake_arun(self, prompt, **kwargs):
        if type(self.model).__name__ == "Groq" and groq_should_fail["value"]:
            raise RuntimeError("simulated groq outage")
        return RunResponse(content=CANNED_OUTPUTS[self.response_model])

    monkeypatch.setattr(Agent, "arun", fake_arun)


async def seed_verified_event(db, seed_text: str, verified_at, status=EventStatusEnum.VERIFIED):
    embedding = fake_embedding(seed_text)
    return await event_repo.create(
        db,
        {
            "title": seed_text,
            "summary": seed_text,
            "theme": seed_text,
            "theme_embedding": embedding,
            "ethical_alignment": seed_text,
            "ethical_alignment_embedding": embedding,
            "target_audience": seed_text,
            "target_audience_embedding": embedding,
            "industry": seed_text,
            "industry_embedding": embedding,
            "brand_voice": seed_text,
            "brand_voice_embedding": embedding,
            "status": status,
            "verified_at": verified_at,
        },
    )


def brand_payload(seed_text: str, name: str) -> dict:
    return {
        "name": name,
        "brand_identity": seed_text,
        "brand_values": seed_text,
        "target_audience": seed_text,
        "industry": seed_text,
        "brand_voice": seed_text,
    }


def make_brand_create(seed_text: str, name: str) -> BrandCreate:
    return BrandCreate(**brand_payload(seed_text, name))


async def opportunities_for_brand(db, brand_id):
    return (
        (await db.execute(select(Opportunity).where(Opportunity.brand_id == brand_id)))
        .scalars()
        .all()
    )


# ---------------------------------------------------------------------------
# 1. Happy path — new event, existing brand
# ---------------------------------------------------------------------------


async def test_happy_path_signal_to_feed_with_feedback(db, client):
    brand, _ = await make_brand_with_owner(
        db, "happy@example.com", "pw", brand_payload(ALIGNED_TEXT, "HappyBrand")
    )

    signal = await trend_signal_repo.create_if_not_exists(
        db,
        source="currentsapi",
        external_id="lifecycle-happy-1",
        title=f"Breaking: {ALIGNED_TEXT}",
        url="https://example.com/lifecycle-happy-1",
        published_at=None,
        raw_payload={"description": f"Full coverage of {ALIGNED_TEXT}."},
    )
    await db.commit()

    # The only entry point: publish the event, let the real bus cascade
    # ingestion -> clustering -> enrichment -> matchmaking -> risk + creative.
    await bus.publish("signal.ingested", signal_id=str(signal.id))

    # signal.event_id was set via a different session inside the handler chain.
    await db.refresh(signal)
    event = await event_repo.get(db, signal.event_id)
    assert event.status == EventStatusEnum.VERIFIED

    opportunities = await opportunities_for_brand(db, brand.id)
    assert len(opportunities) == 1
    opportunity = opportunities[0]

    risk = (
        await db.execute(select(RiskAssessment).where(RiskAssessment.opportunity_id == opportunity.id))
    ).scalar_one_or_none()
    campaign = (
        await db.execute(
            select(CampaignRecommendation).where(
                CampaignRecommendation.opportunity_id == opportunity.id
            )
        )
    ).scalar_one_or_none()
    assert risk is not None
    assert campaign is not None

    # Now the platform-facing half: real HTTP, real login.
    token = await login_and_get_token(client, "happy@example.com", "pw")

    list_response = await client.get("/opportunities", headers=auth_headers(token))
    assert list_response.status_code == 200
    assert list_response.json()["total"] == 1
    assert list_response.json()["items"][0]["id"] == str(opportunity.id)

    detail_response = await client.get(
        f"/opportunities/{opportunity.id}", headers=auth_headers(token)
    )
    assert detail_response.status_code == 200

    feedback_response = await client.post(
        f"/opportunities/{opportunity.id}/feedback",
        json={"feedback": "up"},
        headers=auth_headers(token),
    )
    assert feedback_response.status_code == 200

    platform_event = (
        await db.execute(
            select(PlatformEvent).where(PlatformEvent.opportunity_id == opportunity.id)
        )
    ).scalar_one()
    assert platform_event.feedback == "up"


# ---------------------------------------------------------------------------
# 2. Backfill path — new brand, existing events
# ---------------------------------------------------------------------------


async def test_backfill_path_new_brand_existing_events(db):
    now = datetime.now(timezone.utc)
    aligned_event = await seed_verified_event(db, ALIGNED_TEXT, now - timedelta(days=1))
    await seed_verified_event(db, UNRELATED_TEXT + " one", now - timedelta(days=1))
    await seed_verified_event(db, UNRELATED_TEXT + " two", now - timedelta(days=1))
    await db.commit()

    # Onboarding is the trigger; everything after 'brand.onboarded' runs via the bus.
    brand = await brand_service.onboard_brand(db, make_brand_create(ALIGNED_TEXT, "BackfillBrand"))

    opportunities = await opportunities_for_brand(db, brand.id)
    assert len(opportunities) == 1
    assert opportunities[0].event_id == aligned_event.id

    risk = (
        await db.execute(
            select(RiskAssessment).where(RiskAssessment.opportunity_id == opportunities[0].id)
        )
    ).scalar_one_or_none()
    campaign = (
        await db.execute(
            select(CampaignRecommendation).where(
                CampaignRecommendation.opportunity_id == opportunities[0].id
            )
        )
    ).scalar_one_or_none()
    assert risk is not None
    assert campaign is not None


# ---------------------------------------------------------------------------
# 3. Resilience path — Groq fails mid-pipeline
# ---------------------------------------------------------------------------


async def test_resilience_path_groq_failure_falls_back_to_mistral(db, client, groq_should_fail):
    groq_should_fail["value"] = True

    brand, _ = await make_brand_with_owner(
        db, "resilient@example.com", "pw", brand_payload(ALIGNED_TEXT, "ResilientBrand")
    )

    signal = await trend_signal_repo.create_if_not_exists(
        db,
        source="currentsapi",
        external_id="lifecycle-resilience-1",
        title=f"Breaking: {ALIGNED_TEXT}",
        url="https://example.com/lifecycle-resilience-1",
        published_at=None,
        raw_payload={"description": f"Full coverage of {ALIGNED_TEXT}."},
    )
    await db.commit()

    await bus.publish("signal.ingested", signal_id=str(signal.id))

    await db.refresh(signal)
    event = await event_repo.get(db, signal.event_id)
    assert event.status == EventStatusEnum.VERIFIED

    opportunities = await opportunities_for_brand(db, brand.id)
    assert len(opportunities) == 1
    opportunity = opportunities[0]

    assert (
        await db.execute(select(RiskAssessment).where(RiskAssessment.opportunity_id == opportunity.id))
    ).scalar_one_or_none() is not None
    assert (
        await db.execute(
            select(CampaignRecommendation).where(
                CampaignRecommendation.opportunity_id == opportunity.id
            )
        )
    ).scalar_one_or_none() is not None

    # Every stage was actually served by Mistral (not silently skipped).
    mistral_endpoints = set(
        (
            await db.execute(
                select(APIUsageLog.endpoint).where(APIUsageLog.provider == APIProviderEnum.MISTRAL)
            )
        )
        .scalars()
        .all()
    )
    assert {"event_intelligence", "matchmaking", "risk_assessment", "creative_assistant"} <= mistral_endpoints

    # Groq was genuinely attempted at least once (not skipped from the start) —
    # event_intelligence always runs first, before any failures could open
    # the circuit breaker.
    groq_calls = (
        await db.execute(
            select(APIUsageLog).where(
                APIUsageLog.provider == APIProviderEnum.GROQ,
                APIUsageLog.endpoint == "event_intelligence",
            )
        )
    ).scalar_one_or_none()
    assert groq_calls is not None

    # And the API layer itself never 500s despite the failures underneath.
    token = await login_and_get_token(client, "resilient@example.com", "pw")
    response = await client.get(f"/opportunities/{opportunity.id}", headers=auth_headers(token))
    assert response.status_code == 200


# ---------------------------------------------------------------------------
# 4. Multi-tenancy boundary
# ---------------------------------------------------------------------------


async def test_multi_tenancy_boundary(db, client):
    brand_a, _ = await make_brand_with_owner(
        db, "tenant-a@example.com", "pw", brand_payload(ALIGNED_TEXT, "TenantA")
    )
    brand_b, _ = await make_brand_with_owner(
        db, "tenant-b@example.com", "pw", brand_payload(OTHER_ALIGNED_TEXT, "TenantB")
    )

    signal = await trend_signal_repo.create_if_not_exists(
        db,
        source="currentsapi",
        external_id="lifecycle-tenancy-1",
        title=f"Breaking: {ALIGNED_TEXT}",
        url="https://example.com/lifecycle-tenancy-1",
        published_at=None,
        raw_payload={"description": f"Full coverage of {ALIGNED_TEXT}."},
    )
    await db.commit()

    await bus.publish("signal.ingested", signal_id=str(signal.id))

    opportunities_a = await opportunities_for_brand(db, brand_a.id)
    opportunities_b = await opportunities_for_brand(db, brand_b.id)
    assert len(opportunities_a) == 1
    assert opportunities_b == []

    token_a = await login_and_get_token(client, "tenant-a@example.com", "pw")
    token_b = await login_and_get_token(client, "tenant-b@example.com", "pw")

    list_as_b = await client.get("/opportunities", headers=auth_headers(token_b))
    assert list_as_b.status_code == 200
    assert list_as_b.json()["total"] == 0

    forbidden = await client.get(
        f"/opportunities/{opportunities_a[0].id}", headers=auth_headers(token_b)
    )
    assert forbidden.status_code == 403

    allowed = await client.get(
        f"/opportunities/{opportunities_a[0].id}", headers=auth_headers(token_a)
    )
    assert allowed.status_code == 200


# ---------------------------------------------------------------------------
# 5. Retention path
# ---------------------------------------------------------------------------


async def test_retention_path_archived_event_excluded_from_backfill(db):
    archival_days = get_settings().event_archival_days
    now = datetime.now(timezone.utc)
    stale_event = await seed_verified_event(db, ALIGNED_TEXT, now - timedelta(days=archival_days + 5))
    await db.commit()

    archived_count = await _archive_stale_events()
    assert archived_count == 1
    await db.refresh(stale_event)
    assert stale_event.status == EventStatusEnum.ARCHIVED

    brand = await brand_service.onboard_brand(db, make_brand_create(ALIGNED_TEXT, "RetentionBrand"))

    opportunities = await opportunities_for_brand(db, brand.id)
    assert opportunities == []
