from agno.embedder.mistral import MistralEmbedder
from agno.models.groq import Groq
from agno.models.mistral import MistralChat

from app.core.config import get_settings

settings = get_settings()


def get_reasoning_model() -> Groq:
    return Groq(id="llama-3.3-70b-versatile", api_key=settings.groq_api_key)


def get_fallback_model() -> MistralChat:
    return MistralChat(id="mistral-large-latest", api_key=settings.mistral_api_key)


def get_embedder() -> MistralEmbedder:
    return MistralEmbedder(id="mistral-embed", dimensions=1024, api_key=settings.mistral_api_key)
