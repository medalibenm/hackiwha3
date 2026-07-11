import asyncio
from collections import defaultdict
from collections.abc import Awaitable, Callable
from typing import Any

from app.core.logging import get_logger

logger = get_logger(__name__)

Handler = Callable[..., Awaitable[Any]]


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[Handler]] = defaultdict(list)

    def subscribe(self, event_name: str, handler: Handler) -> None:
        self._subscribers[event_name].append(handler)
        logger.info("event.subscribed", event_name=event_name, handler=handler.__qualname__)

    async def publish(self, event_name: str, **payload: Any) -> None:
        handlers = self._subscribers.get(event_name, [])
        logger.info(
            "event.published", event_name=event_name, subscriber_count=len(handlers), **payload
        )
        if not handlers:
            return
        await asyncio.gather(
            *(self._run_handler(handler, event_name, payload) for handler in handlers)
        )

    async def _run_handler(
        self, handler: Handler, event_name: str, payload: dict[str, Any]
    ) -> None:
        try:
            await handler(**payload)
        except Exception:
            logger.exception(
                "event.handler_failed", event_name=event_name, handler=handler.__qualname__
            )


bus = EventBus()
