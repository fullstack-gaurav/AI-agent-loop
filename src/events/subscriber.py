from events.event_manager import event_bus
from events.event_types import BaseEvent
from events.handlers import log_agent_activity


def register() -> None:
    for event_type in BaseEvent.__subclasses__():
        event_bus.subscribe(event_type, log_agent_activity)


register()
