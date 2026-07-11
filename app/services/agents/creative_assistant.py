from agno.agent import Agent
from agno.models.base import Model
from pydantic import BaseModel

from app.core.ai_resilience import run_with_fallback

INSTRUCTIONS = [
    "You are given the context of an event, a brand, and a proposed event-brand opportunity.",
    "Generate campaign ideas the brand's marketing team could use to act on this opportunity.",
    "concepts: high-level campaign concepts.",
    "content_ideas: concrete pieces of content the brand could produce.",
    "ad_angles: distinct angles or hooks for paid ads.",
    "cta: a single suggested call-to-action.",
    "Reflect the brand's stated brand_voice in tone throughout — never generic, always at least "
    "one item per list.",
]


class CreativeAssistantOutput(BaseModel):
    concepts: list[str]
    content_ideas: list[str]
    ad_angles: list[str]
    cta: str


def build_creative_assistant_agent(model: Model) -> Agent:
    return Agent(
        model=model,
        name="CreativeAssistantAgent",
        description="Generates campaign concepts, content ideas, ad angles, and a CTA for an opportunity.",
        instructions=INSTRUCTIONS,
        response_model=CreativeAssistantOutput,
    )


async def run_creative_assistant(context: str) -> CreativeAssistantOutput:
    response = await run_with_fallback(
        build_creative_assistant_agent, context, endpoint="creative_assistant"
    )
    return response.content
