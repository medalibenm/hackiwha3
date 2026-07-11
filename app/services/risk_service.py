import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import OpportunityNotFoundException
from app.core.logging import get_logger
from app.models.risk_assessment import RiskAssessment
from app.repositories import opportunity_repo, risk_assessment_repo
from app.services.agents.risk_assessment import run_risk_assessment
from app.services.opportunity_context import build_context

logger = get_logger(__name__)


async def assess(db: AsyncSession, opportunity_id: uuid.UUID) -> RiskAssessment:
    """Runs the Risk Assessment Agent for an opportunity and always creates a
    row — a risky opportunity gets flagged, never silently dropped. Idempotent:
    if an assessment already exists (unique per opportunity), returns it."""
    existing = await risk_assessment_repo.get_by_opportunity(db, opportunity_id)
    if existing is not None:
        return existing

    opportunity = await opportunity_repo.get_with_event_and_brand(db, opportunity_id)
    if opportunity is None:
        raise OpportunityNotFoundException(f"Opportunity {opportunity_id} not found")

    context = build_context(opportunity.event, opportunity.brand, opportunity)
    output = await run_risk_assessment(context)

    assessment = await risk_assessment_repo.create(
        db,
        opportunity_id,
        {
            "risk_level": output.risk_level,
            "risk_factors": output.risk_factors,
            "recommendation": output.recommendation,
        },
    )
    await db.commit()

    logger.info("risk.assessed", opportunity_id=str(opportunity_id), risk_level=output.risk_level)
    return assessment
