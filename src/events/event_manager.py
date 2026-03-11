import asyncio
from typing import Callable, Dict, List, Type

from common.logging import get_logger
from events.event_types import BaseEvent

logger = get_logger(__name__)


class EventManager:
    def __init__(self) -> None:
        self._listeners: Dict[Type[BaseEvent], List[Callable]] = {}

    def subscribe(self, event_type: Type[BaseEvent], handler: Callable) -> None:
        """Register an async handler for one event class. The same handler is not added twice."""
        listeners = self._listeners.setdefault(event_type, [])
        if handler not in listeners:
            listeners.append(handler)

    async def publish(self, event: BaseEvent) -> None:
        """Run handlers for this event's exact class. One handler failure does not stop the others."""
        handlers = self._listeners.get(type(event), [])
        if not handlers:
            return
        results = await asyncio.gather(
            *(handler(event) for handler in handlers),
            return_exceptions=True,
        )
        for handler, result in zip(handlers, results):
            if isinstance(result, Exception):
                logger.error(
                    f"{type(event).__name__} handler {handler.__name__} failed: {result}",
                    exc_info=result,
                )


event_bus = EventManager()
