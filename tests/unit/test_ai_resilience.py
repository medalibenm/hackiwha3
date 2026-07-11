from pydantic import BaseModel

from app.core.ai_resilience import run_with_fallback


class DummyOutput(BaseModel):
    value: str


class DummyResponse:
    def __init__(self, content):
        self.content = content
        self.metrics = None


class DummyAgent:
    def __init__(self, model, content):
        self.model = model
        self.response_model = DummyOutput
        self.name = "DummyAgent"
        self._content = content

    async def arun(self, prompt, **kwargs):
        return DummyResponse(self._content)


async def test_unstructured_groq_output_falls_back_to_mistral(db):
    """Reproduces a real bug: Agno can silently return raw unparsed text
    instead of raising when it fails to coerce a response into the
    response_model. run_with_fallback must treat that as a Groq failure and
    retry against Mistral, not pass the bad string through as success."""

    def agent_factory(model):
        is_groq = type(model).__name__ == "Groq"
        content = "not a parsed object" if is_groq else DummyOutput(value="ok")
        return DummyAgent(model, content)

    response = await run_with_fallback(agent_factory, "prompt", endpoint="dummy")

    assert isinstance(response.content, DummyOutput)
    assert response.content.value == "ok"
