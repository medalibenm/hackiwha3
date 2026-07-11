from agno.agent import Agent
from agno.models.base import Model
from pydantic import BaseModel, field_validator

from app.core.ai_resilience import run_with_fallback
from app.models.enums import RiskLevelEnum

INSTRUCTIONS = [
    "You are given the context of an event, a brand, and a proposed event-brand opportunity.",
    "Assess the reputational and brand-safety risk of the brand acting on this opportunity.",
    f"risk_level: exactly one of {[e.value for e in RiskLevelEnum]} (uppercase, no other value).",
    "risk_factors: a list of specific, concrete factors driving that risk level (empty list only "
    "if there are genuinely none).",
    "recommendation: a short, actionable recommendation for the brand.",
    "Never silently drop a risky opportunity — always produce an assessment, even for high risk.",
]


class RiskAssessmentOutput(BaseModel):
    risk_level: RiskLevelEnum
    risk_factors: list[str]
    recommendation: str

    @field_validator("risk_level", mode="before")
    @classmethod
    def _normalize_enum_case(cls, value: object) -> object:
        return value.upper() if isinstance(value, str) else value


def build_risk_assessment_agent(model: Model) -> Agent:
    return Agent(
        model=model,
        name="RiskAssessmentAgent",
        description="Assesses brand-safety risk for an event-brand opportunity.",
        instructions=INSTRUCTIONS,
        response_model=RiskAssessmentOutput,
    )


async def run_risk_assessment(context: str) -> RiskAssessmentOutput:
    response = await run_with_fallback(
        build_risk_assessment_agent, context, endpoint="risk_assessment"
    )
    return response.content
