"""These two tests exercise the real CreativeAssistantAgent (live Groq call).
Mocking the agent here would make the assertions tautological — the SOP asks
whether the *actual* LLM output has content in every list and reflects the
brand's voice, which only a live call can answer."""

from app.repositories import brand_repo, event_repo, opportunity_repo
from app.services import creative_service
from tests.fakes import fake_embedding

EVENT_SEED = "major music streaming platform launches ai powered playlist curator"


async def make_opportunity(db, brand_voice: str):
    embedding = fake_embedding(EVENT_SEED)
    event = await event_repo.create(
        db,
        {
            "title": "Major music streaming platform launches AI playlist curator",
            "summary": "A leading streaming service unveiled an AI feature that builds "
            "personalized playlists from listening habits, drawing strong user interest.",
            "theme": "AI-driven music personalization",
            "theme_embedding": embedding,
            "ethical_alignment": "positive, enhances user experience",
            "ethical_alignment_embedding": embedding,
            "target_audience": "music streaming subscribers, tech-forward listeners",
            "target_audience_embedding": embedding,
            "industry": "music streaming, consumer technology",
            "industry_embedding": embedding,
            "brand_voice": "innovative and enthusiastic",
            "brand_voice_embedding": embedding,
        },
    )
    brand = await brand_repo.create(
        db,
        {
            "name": "PulseAudio",
            "brand_identity": "wireless headphone and speaker brand for young creatives",
            "brand_values": "self-expression, energy, community",
            "target_audience": "music streaming subscribers aged 18-30",
            "industry": "consumer audio technology",
            "brand_voice": brand_voice,
        },
    )
    opportunity = await opportunity_repo.create(
        db,
        {
            "event_id": event.id,
            "brand_id": brand.id,
            "similarity_theme": 0.8,
            "similarity_ethical": 0.8,
            "similarity_audience": 0.85,
            "similarity_industry": 0.9,
            "similarity_voice": 0.75,
            "composite_score": 0.82,
            "relevance_score": 0.85,
            "confidence_score": 0.8,
            "match_reasoning": {"theme": "Both center on music-driven personalization."},
        },
    )
    await db.commit()
    return opportunity


async def test_creative_output_has_content_in_every_list(db):
    opportunity = await make_opportunity(db, "energetic, bold, and youthful")

    recommendation = await creative_service.generate(db, opportunity.id)

    assert len(recommendation.concepts) >= 1
    assert len(recommendation.content_ideas) >= 1
    assert len(recommendation.ad_angles) >= 1
    assert recommendation.cta and len(recommendation.cta) > 0


async def test_creative_output_reflects_brand_voice(db):
    # An explicit, checkable formatting cue — a real spot-check on tone
    # without requiring exact wording.
    opportunity = await make_opportunity(
        db, "urgent, adrenaline-pumping, exclamation-point energy"
    )

    recommendation = await creative_service.generate(db, opportunity.id)

    combined = " ".join(
        [
            *recommendation.concepts,
            *recommendation.content_ideas,
            *recommendation.ad_angles,
            recommendation.cta,
        ]
    )
    assert "!" in combined
