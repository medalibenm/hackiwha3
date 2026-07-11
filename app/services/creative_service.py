import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import OpportunityNotFoundException
from app.core.logging import get_logger
from app.models.campaign_recommendation import CampaignRecommendation
from app.repositories import campaign_recommendation_repo, opportunity_repo
from app.services.agents.creative_assistant import run_creative_assistant
from app.services.opportunity_context import build_context

logger = get_logger(__name__)


async def generate(db: AsyncSession, opportunity_id: uuid.UUID) -> CampaignRecommendation:
    """Runs the Creative Assistant Agent for an opportunity and persists the
    result. Idempotent: if a recommendation already exists (unique per
    opportunity), returns it instead of generating a duplicate."""
    existing = await campaign_recommendation_repo.get_by_opportunity(db, opportunity_id)
    if existing is not None:
        return existing

    opportunity = await opportunity_repo.get_with_event_and_brand(db, opportunity_id)
    if opportunity is None:
        raise OpportunityNotFoundException(f"Opportunity {opportunity_id} not found")

    context = build_context(opportunity.event, opportunity.brand, opportunity)
    output = await run_creative_assistant(context)

    recommendation = await campaign_recommendation_repo.create(
        db,
        opportunity_id,
        {
            "concepts": output.concepts,
            "content_ideas": output.content_ideas,
            "ad_angles": output.ad_angles,
            "cta": output.cta,
        },
    )
    await db.commit()

    logger.info("creative.generated", opportunity_id=str(opportunity_id))
    return recommendation
