from common.logging import get_logger
from events.event_types import (
    AgentCompletedEvent,
    AgentErrorEvent,
    AgentRunningEvent,
    AgentStartedEvent,
    BaseEvent,
    ToolExecutionEvent,
)
logger = get_logger(__name__)


async def log_agent_activity(event: BaseEvent) -> None:
    """Write one line for every agent event."""
    session_id = getattr(event, "session_id", "-")
    if isinstance(event, AgentStartedEvent):
        logger.info(f"Session {session_id}: Agent started for user {event.user_id}")
    elif isinstance(event, AgentRunningEvent):
        logger.info(f"Session {session_id}: Agent running for user {event.user_id}")
    elif isinstance(event, ToolExecutionEvent):
        server = event.server or "unknown"
        logger.info(f"Session {session_id}: Executing tool [{event.tool_name}] on {server}")
    elif isinstance(event, AgentCompletedEvent):
        logger.info(f"Session {session_id}: Agent completed for user {event.user_id}")
    elif isinstance(event, AgentErrorEvent):
        logger.error(f"Session {session_id}: Agent encountered error -> {event.error_message}")
    else:
        logger.info(f"Session {session_id}: {type(event).__name__}")


async def broadcast_to_websocket_or_sse(event: BaseEvent) -> None:
    """Placeholder for a later client push. Not subscribed until a transport exists."""
    if isinstance(event, ToolExecutionEvent):
        return

