import pytest
from sqlalchemy import select

from app.models.enums import RiskLevelEnum
from app.models.risk_assessment import RiskAssessment
from app.repositories import brand_repo, event_repo, opportunity_repo
from app.services import risk_service
from app.services.agents.risk_assessment import RiskAssessmentOutput
from tests.fakes import fake_embedding


async def make_opportunity(db, event_seed: str):
    embedding = fake_embedding(event_seed)
    event = await event_repo.create(
        db,
        {
            "title": event_seed,
            "summary": event_seed,
            "theme": event_seed,
            "theme_embedding": embedding,
            "ethical_alignment": event_seed,
            "ethical_alignment_embedding": embedding,
            "target_audience": event_seed,
            "target_audience_embedding": embedding,
            "industry": event_seed,
            "industry_embedding": embedding,
            "brand_voice": event_seed,
            "brand_voice_embedding": embedding,
        },
    )
    brand = await brand_repo.create(
        db,
        {
            "name": "TestBrand",
            "brand_identity": "test brand identity",
            "brand_values": "test brand values",
            "target_audience": "test audience",
            "industry": "test industry",
            "brand_voice": "test voice",
        },
    )
    opportunity = await opportunity_repo.create(
        db,
        {
            "event_id": event.id,
            "brand_id": brand.id,
            "similarity_theme": 0.8,
            "similarity_ethical": 0.8,
            "similarity_audience": 0.8,
            "similarity_industry": 0.8,
            "similarity_voice": 0.8,
            "composite_score": 0.8,
            "relevance_score": 0.8,
            "confidence_score": 0.8,
            "match_reasoning": {"theme": "aligned"},
        },
    )
    await db.commit()
    return opportunity


async def test_politically_sensitive_event_scores_high_risk(db, monkeypatch):
    async def fake_agent(context: str):
        return RiskAssessmentOutput(
            risk_level=RiskLevelEnum.HIGH,
            risk_factors=["Politically divisive topic", "Potential backlash from polarized audiences"],
            recommendation="Avoid direct association; monitor sentiment before proceeding.",
        )

    monkeypatch.setattr(risk_service, "run_risk_assessment", fake_agent)

    opportunity = await make_opportunity(db, "controversial election redistricting proposal")
    assessment = await risk_service.assess(db, opportunity.id)

    assert assessment.risk_level == RiskLevelEnum.HIGH
    assert len(assessment.risk_factors) > 0


async def test_neutral_event_scores_low_risk(db, monkeypatch):
    async def fake_agent(context: str):
        return RiskAssessmentOutput(
            risk_level=RiskLevelEnum.LOW,
            risk_factors=[],
            recommendation="Safe to proceed with standard co-marketing.",
        )

    monkeypatch.setattr(risk_service, "run_risk_assessment", fake_agent)

    opportunity = await make_opportunity(db, "new product line launch event")
    assessment = await risk_service.assess(db, opportunity.id)

    assert assessment.risk_level == RiskLevelEnum.LOW


async def test_exactly_one_assessment_per_opportunity(db, monkeypatch):
    calls = {"count": 0}

    async def fake_agent(context: str):
        calls["count"] += 1
        return RiskAssessmentOutput(
            risk_level=RiskLevelEnum.LOW, risk_factors=[], recommendation="ok"
        )

    monkeypatch.setattr(risk_service, "run_risk_assessment", fake_agent)

    opportunity = await make_opportunity(db, "quarterly earnings report release")
    first = await risk_service.assess(db, opportunity.id)
    second = await risk_service.assess(db, opportunity.id)

    assert first.id == second.id
    assert calls["count"] == 1

    rows = (
        (await db.execute(select(RiskAssessment).where(RiskAssessment.opportunity_id == opportunity.id)))
        .scalars()
        .all()
    )
    assert len(rows) == 1
