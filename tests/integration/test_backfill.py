from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import select

from app.core.config import get_settings
from app.events import brand_events, matchmaking_events
from app.events.bus import bus
from app.models.campaign_recommendation import CampaignRecommendation
from app.models.enums import EventStatusEnum
from app.models.opportunity import Opportunity
from app.models.risk_assessment import RiskAssessment
from app.repositories import event_repo
from app.schemas.brand import BrandCreate
from app.services import brand_service, creative_service, matchmaking_service, risk_service
from app.services.agents.creative_assistant import CreativeAssistantOutput
from app.services.agents.matchmaking import MatchmakingOutput
from app.services.agents.risk_assessment import RiskAssessmentOutput
from app.models.enums import RiskLevelEnum
from tests.fakes import fake_embed_text, fake_embedding

ALIGNED_TEXT = "sustainable outdoor hiking gear for eco conscious adventurers"
UNRELATED_TEXT = "luxury downtown nightlife cocktail lounge experience"

NEW_BRAND = BrandCreate(
    name="TrailBlaze",
    brand_identity="sustainable outdoor hiking gear for eco conscious adventurers",
    brand_values="sustainable outdoor hiking gear for eco conscious adventurers",
    target_audience="sustainable outdoor hiking gear for eco conscious adventurers",
    industry="sustainable outdoor hiking gear for eco conscious adventurers",
    brand_voice="sustainable outdoor hiking gear for eco conscious adventurers",
)


@pytest.fixture(autouse=True)
def _wire_real_pipeline_and_fake_agents(monkeypatch):
    # Wire the exact real handlers this feature touches, without relying on
    # the process-global register_all_subscribers() (its `_registered` guard
    # would silently no-op on any run after the first, since conftest wipes
    # bus._subscribers between tests but not that flag).
    bus.subscribe("brand.onboarded", brand_events.handle_brand_onboarded)
    bus.subscribe("opportunity.created", matchmaking_events.handle_opportunity_created_risk)
    bus.subscribe("opportunity.created", matchmaking_events.handle_opportunity_created_creative)

    monkeypatch.setattr(brand_service, "embed_text", fake_embed_text)

    async def fake_matchmaking(event_axes, brand_axes, cosine_scores):
        return MatchmakingOutput(
            relevance_score=0.9, confidence_score=0.85, match_reasoning={"theme": "aligned"}
        )

    async def fake_risk(context):
        return RiskAssessmentOutput(risk_level=RiskLevelEnum.LOW, risk_factors=[], recommendation="ok")

    async def fake_creative(context):
        return CreativeAssistantOutput(
            concepts=["concept"], content_ideas=["idea"], ad_angles=["angle"], cta="Act now"
        )

    monkeypatch.setattr(matchmaking_service, "run_matchmaking", fake_matchmaking)
    monkeypatch.setattr(risk_service, "run_risk_assessment", fake_risk)
    monkeypatch.setattr(creative_service, "run_creative_assistant", fake_creative)


async def make_verified_event(db, seed_text: str, verified_at, status=EventStatusEnum.VERIFIED):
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


async def test_backfill_creates_one_opportunity_with_risk_and_creative_attached(db):
    now = datetime.now(timezone.utc)
    await make_verified_event(db, ALIGNED_TEXT, now - timedelta(days=2))
    for i in range(4):
        await make_verified_event(db, f"{UNRELATED_TEXT} variant {i}", now - timedelta(days=3))
    await db.commit()

    brand = await brand_service.onboard_brand(db, NEW_BRAND)

    opportunities = (
        (await db.execute(select(Opportunity).where(Opportunity.brand_id == brand.id)))
        .scalars()
        .all()
    )
    assert len(opportunities) == 1

    opportunity = opportunities[0]
    risk = (
        await db.execute(
            select(RiskAssessment).where(RiskAssessment.opportunity_id == opportunity.id)
        )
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


async def test_events_older_than_backfill_window_are_not_considered(db):
    window = get_settings().backfill_window_days
    now = datetime.now(timezone.utc)
    await make_verified_event(db, ALIGNED_TEXT, now - timedelta(days=window + 3))
    await db.commit()

    brand = await brand_service.onboard_brand(db, NEW_BRAND)

    opportunities = (
        (await db.execute(select(Opportunity).where(Opportunity.brand_id == brand.id)))
        .scalars()
        .all()
    )
    assert opportunities == []


async def test_archived_events_are_never_backfilled(db):
    now = datetime.now(timezone.utc)
    await make_verified_event(
        db, ALIGNED_TEXT, now - timedelta(days=1), status=EventStatusEnum.ARCHIVED
    )
    await db.commit()

    brand = await brand_service.onboard_brand(db, NEW_BRAND)

    opportunities = (
        (await db.execute(select(Opportunity).where(Opportunity.brand_id == brand.id)))
        .scalars()
        .all()
    )
    assert opportunities == []
