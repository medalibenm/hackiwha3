import asyncio
import time
from collections.abc import Callable
from decimal import Decimal
from typing import Any

from agno.agent import Agent
from agno.models.base import Model
from agno.run.response import RunResponse

from app.core.ai_models import get_embedder, get_fallback_model, get_reasoning_model
from app.core.exceptions import LLMProviderExhaustedException
from app.core.logging import get_logger
from app.database.session import async_session_factory
from app.models.api_usage_log import APIUsageLog
from app.models.enums import APIProviderEnum

logger = get_logger(__name__)


class CircuitBreaker:
    """Trips after `failure_threshold` consecutive failures, skipping the
    guarded call for `cooldown_seconds` before allowing a probe attempt again.
    """

    def __init__(self, failure_threshold: int = 3, cooldown_seconds: float = 60.0) -> None:
        self.failure_threshold = failure_threshold
        self.cooldown_seconds = cooldown_seconds
        self._consecutive_failures = 0
        self._opened_at: float | None = None

    def is_open(self) -> bool:
        if self._opened_at is None:
            return False
        if time.monotonic() - self._opened_at >= self.cooldown_seconds:
            self._opened_at = None
            self._consecutive_failures = 0
            return False
        return True

    def record_success(self) -> None:
        self._consecutive_failures = 0
        self._opened_at = None

    def record_failure(self) -> None:
        self._consecutive_failures += 1
        if self._consecutive_failures >= self.failure_threshold and self._opened_at is None:
            self._opened_at = time.monotonic()


groq_circuit_breaker = CircuitBreaker(failure_threshold=3, cooldown_seconds=60.0)


async def log_usage(
    provider: APIProviderEnum,
    endpoint: str | None = None,
    calls: int = 1,
    tokens_in: int | None = None,
    tokens_out: int | None = None,
    cost_estimate: Decimal | None = None,
) -> None:
    async with async_session_factory() as session:
        session.add(
            APIUsageLog(
                provider=provider,
                endpoint=endpoint,
                calls=calls,
                tokens_in=tokens_in,
                tokens_out=tokens_out,
                cost_estimate=cost_estimate,
            )
        )
        await session.commit()


def _extract_tokens(response: RunResponse) -> tuple[int | None, int | None]:
    metrics = response.metrics or {}
    tokens_in = sum(metrics.get("input_tokens", [])) or None
    tokens_out = sum(metrics.get("output_tokens", [])) or None
    return tokens_in, tokens_out


def _ensure_structured(agent: Agent, response: RunResponse) -> None:
    """Agno silently falls back to the raw text content (instead of raising)
    when it can't coerce a response into the agent's response_model. Treat
    that as a hard failure of this provider so run_with_fallback actually
    retries against the other provider instead of returning bad data."""
    response_model = agent.response_model
    if response_model is not None and not isinstance(response.content, response_model):
        raise ValueError(
            f"{agent.name} failed to produce structured {response_model.__name__} output "
            f"(got {type(response.content).__name__})"
        )


async def _run_mistral_fallback(
    agent_factory: Callable[[Model], Agent],
    prompt: str,
    endpoint: str | None,
    fallback_reason: str,
    kwargs: dict[str, Any],
) -> RunResponse:
    try:
        agent = agent_factory(get_fallback_model())
        response = await agent.arun(prompt, **kwargs)
        _ensure_structured(agent, response)
        tokens_in, tokens_out = _extract_tokens(response)
        logger.info(
            "llm.fallback_succeeded",
            provider="mistral",
            endpoint=endpoint,
            fallback_reason=fallback_reason,
        )
        await log_usage(
            provider=APIProviderEnum.MISTRAL,
            endpoint=endpoint,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
        )
        return response
    except Exception as fallback_exc:
        logger.error(
            "llm.fallback_failed",
            provider="mistral",
            endpoint=endpoint,
            fallback_reason=fallback_reason,
            error=str(fallback_exc),
        )
        await log_usage(provider=APIProviderEnum.MISTRAL, endpoint=endpoint)
        raise LLMProviderExhaustedException() from fallback_exc


async def run_with_fallback(
    agent_factory: Callable[[Model], Agent],
    prompt: str,
    *,
    endpoint: str | None = None,
    **kwargs: Any,
) -> RunResponse:
    if groq_circuit_breaker.is_open():
        logger.warning("llm.circuit_open_skipping_groq", endpoint=endpoint)
        return await _run_mistral_fallback(
            agent_factory, prompt, endpoint, "circuit_open", kwargs
        )

    try:
        agent = agent_factory(get_reasoning_model())
        response: RunResponse = await agent.arun(prompt, **kwargs)
        _ensure_structured(agent, response)
        groq_circuit_breaker.record_success()
        tokens_in, tokens_out = _extract_tokens(response)
        logger.info("llm.call_succeeded", provider="groq", endpoint=endpoint)
        await log_usage(
            provider=APIProviderEnum.GROQ,
            endpoint=endpoint,
            tokens_in=tokens_in,
            tokens_out=tokens_out,
        )
        return response
    except Exception as exc:
        groq_circuit_breaker.record_failure()
        logger.warning("llm.call_failed", provider="groq", endpoint=endpoint, error=str(exc))
        await log_usage(provider=APIProviderEnum.GROQ, endpoint=endpoint)
        return await _run_mistral_fallback(agent_factory, prompt, endpoint, str(exc), kwargs)


async def embed_text(text: str) -> list[float]:
    embedder = get_embedder()
    embedding, usage = await asyncio.to_thread(embedder.get_embedding_and_usage, text)
    tokens_in = usage.get("prompt_tokens") or usage.get("total_tokens")
    await log_usage(provider=APIProviderEnum.MISTRAL, endpoint="embed", tokens_in=tokens_in)
    return embedding
