from app.models.brand import Brand
from app.models.event import Event
from app.models.opportunity import Opportunity


def build_context(event: Event, brand: Brand, opportunity: Opportunity) -> str:
    """Shared event+brand+opportunity context fed to the risk and creative agents."""
    return (
        f"Event: {event.title}\n"
        f"Summary: {event.summary}\n"
        f"Theme: {event.theme}\n"
        f"Ethical alignment: {event.ethical_alignment}\n"
        f"Sentiment: {event.sentiment}\n\n"
        f"Brand: {brand.name}\n"
        f"Brand identity: {brand.brand_identity}\n"
        f"Brand values: {brand.brand_values}\n"
        f"Brand voice: {brand.brand_voice}\n\n"
        f"Proposed opportunity — composite score: {opportunity.composite_score:.2f}, "
        f"relevance score: {opportunity.relevance_score:.2f}\n"
        f"Match reasoning: {opportunity.match_reasoning}"
    )
