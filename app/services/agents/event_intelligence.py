from agno.agent import Agent
from agno.models.base import Model
from pydantic import BaseModel, field_validator

from app.core.ai_resilience import run_with_fallback
from app.models.enums import SentimentEnum, TrendStageEnum

INSTRUCTIONS = [
    "You are given a cluster of raw news articles that all describe the same real-world event.",
    "Read all of the articles and produce a single structured analysis of the event.",
    "summary: a concise, brand-agnostic summary of what happened.",
    f"sentiment: exactly one of {[e.value for e in SentimentEnum]} (uppercase, no other value).",
    f"trend_stage: exactly one of {[e.value for e in TrendStageEnum]} (uppercase, no other value), "
    "based on the articles' language and dates.",
    "theme: what the event is fundamentally about.",
    "ethical_alignment: the event's ethical or social charge, described as free text.",
    "target_audience: who this event's narrative reaches or resonates with.",
    "industry: which industries this event touches.",
    "brand_voice: the tone this event carries (e.g. urgent, celebratory, serious).",
    "Every field is required — never leave one blank or generic.",
]


class EventIntelligenceOutput(BaseModel):
    summary: str
    sentiment: SentimentEnum
    trend_stage: TrendStageEnum
    theme: str
    ethical_alignment: str
    target_audience: str
    industry: str
    brand_voice: str

    @field_validator("sentiment", "trend_stage", mode="before")
    @classmethod
    def _normalize_enum_case(cls, value: object) -> object:
        return value.upper() if isinstance(value, str) else value


def build_event_intelligence_agent(model: Model) -> Agent:
    return Agent(
        model=model,
        name="EventIntelligenceAgent",
        description="Extracts a structured, brand-agnostic profile from a cluster of raw news articles.",
        instructions=INSTRUCTIONS,
        response_model=EventIntelligenceOutput,
    )


async def run_event_intelligence(articles_text: str) -> EventIntelligenceOutput:
    response = await run_with_fallback(
        build_event_intelligence_agent, articles_text, endpoint="event_intelligence"
    )
    return response.content
