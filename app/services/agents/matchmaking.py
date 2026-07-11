from agno.agent import Agent
from agno.models.base import Model
from pydantic import BaseModel

from app.core.ai_resilience import run_with_fallback

INSTRUCTIONS = [
    "You are given an event's 5-axis profile, a brand's 5-axis profile, and the 5 raw cosine "
    "similarity scores already computed between matching axis pairs (theme<->brand_identity, "
    "ethical_alignment<->brand_values, target_audience<->target_audience, industry<->industry, "
    "brand_voice<->brand_voice).",
    "relevance_score: your own 0-1 judgment of how relevant this event is to this brand, "
    "informed by but not identical to the raw cosine scores.",
    "confidence_score: how confident you are in that relevance judgment, 0-1.",
    "match_reasoning: an object with one short explanation string per axis (keys: theme, "
    "ethical_alignment, target_audience, industry, brand_voice) — never a single generic blob.",
]


class MatchmakingOutput(BaseModel):
    relevance_score: float
    confidence_score: float
    match_reasoning: dict[str, str]


def build_matchmaking_agent(model: Model) -> Agent:
    return Agent(
        model=model,
        name="MatchmakingAgent",
        description="Scores and explains the match between an event and a brand across 5 axes.",
        instructions=INSTRUCTIONS,
        response_model=MatchmakingOutput,
    )


def build_matchmaking_prompt(
    event_axes: dict[str, str],
    brand_axes: dict[str, str],
    cosine_scores: dict[str, float],
) -> str:
    return (
        f"Event axes:\n{event_axes}\n\n"
        f"Brand axes:\n{brand_axes}\n\n"
        f"Raw cosine similarity scores:\n{cosine_scores}"
    )


async def run_matchmaking(
    event_axes: dict[str, str],
    brand_axes: dict[str, str],
    cosine_scores: dict[str, float],
) -> MatchmakingOutput:
    prompt = build_matchmaking_prompt(event_axes, brand_axes, cosine_scores)
    response = await run_with_fallback(build_matchmaking_agent, prompt, endpoint="matchmaking")
    return response.content
