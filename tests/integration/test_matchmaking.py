import pytest

from app.core.config import get_settings
from app.models.enums import BrandStatusEnum, EventStatusEnum
from app.repositories import brand_repo, event_repo
from app.services import matchmaking_service
from app.services.agents.matchmaking import MatchmakingOutput
from tests.fakes import fake_embedding

AXES = ("theme", "ethical_alignment", "target_audience", "industry", "brand_voice")
FULL_REASONING = {
    "theme": "Both center on sustainable outdoor gear innovation.",
    "ethical_alignment": "Shared emphasis on environmental responsibility.",
    "target_audience": "Same outdoor enthusiast demographic.",
    "industry": "Both operate in outdoor apparel and equipment.",
    "brand_voice": "Adventurous, grounded tone on both sides.",
}


@pytest.fixture(autouse=True)
def _no_llm_calls_unless_expected(monkeypatch):
    async def explode(event_axes, brand_axes, cosine_scores):
        raise AssertionError("MatchmakingAgent should not be called for a below-threshold pair")

    monkeypatch.setattr(matchmaking_service, "run_matchmaking", explode)


async def make_event(db, seed_text: str, status=EventStatusEnum.VERIFIED):
    embedding = fake_embedding(seed_text)
    return await event_repo.create(
        db,
        {
            "title": seed_text,
            "summary": "summary",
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
        },
    )


async def make_brand(db, seed_text: str, status=BrandStatusEnum.ACTIVE):
    embedding = fake_embedding(seed_text)
    return await brand_repo.create(
        db,
        {
            "name": seed_text,
            "brand_identity": seed_text,
            "brand_identity_embedding": embedding,
            "brand_values": seed_text,
            "brand_values_embedding": embedding,
            "target_audience": seed_text,
            "target_audience_embedding": embedding,
            "industry": seed_text,
            "industry_embedding": embedding,
            "brand_voice": seed_text,
            "brand_voice_embedding": embedding,
            "status": status,
        },
    )


ALIGNED_TEXT = "sustainable outdoor hiking gear for eco conscious adventurers"
UNRELATED_TEXT = "luxury downtown nightlife cocktail lounge experience"


async def test_aligned_event_and_brand_creates_opportunity_and_publishes(db, recorder, monkeypatch):
    async def fake_run_matchmaking(event_axes, brand_axes, cosine_scores):
        assert set(event_axes.keys()) == set(AXES)
        assert set(brand_axes.keys()) == set(AXES)
        return MatchmakingOutput(
            relevance_score=0.9, confidence_score=0.85, match_reasoning=FULL_REASONING
        )

    monkeypatch.setattr(matchmaking_service, "run_matchmaking", fake_run_matchmaking)
    recorder.listen("opportunity.created")

    event = await make_event(db, ALIGNED_TEXT)
    brand = await make_brand(db, ALIGNED_TEXT)
    await db.commit()

    created = await matchmaking_service.match_event_to_brands(db, event.id)

    assert len(created) == 1
    opportunity = created[0]
    assert opportunity.brand_id == brand.id
    assert opportunity.composite_score >= get_settings().matchmaking_composite_threshold
    assert opportunity.relevance_score == 0.9
    assert set(opportunity.match_reasoning.keys()) == set(AXES)
    assert recorder.events["opportunity.created"] == [{"opportunity_id": str(opportunity.id)}]


async def test_unrelated_brand_below_threshold_no_opportunity_no_llm_call(db):
    event = await make_event(db, ALIGNED_TEXT)
    brand = await make_brand(db, UNRELATED_TEXT)
    await db.commit()

    created = await matchmaking_service.match_event_to_brands(db, event.id)

    assert created == []


async def test_duplicate_run_does_not_create_duplicate_opportunity(db, monkeypatch):
    async def fake_run_matchmaking(event_axes, brand_axes, cosine_scores):
        return MatchmakingOutput(
            relevance_score=0.9, confidence_score=0.85, match_reasoning=FULL_REASONING
        )

    monkeypatch.setattr(matchmaking_service, "run_matchmaking", fake_run_matchmaking)

    event = await make_event(db, ALIGNED_TEXT)
    brand = await make_brand(db, ALIGNED_TEXT)
    await db.commit()

    first_run = await matchmaking_service.match_event_to_brands(db, event.id)
    second_run = await matchmaking_service.match_event_to_brands(db, event.id)

    assert len(first_run) == 1
    assert second_run == []
