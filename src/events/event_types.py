from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict

import pytz


def _now_ist() -> datetime:
    return datetime.now(pytz.timezone("Asia/Kolkata"))


@dataclass(frozen=True, kw_only=True)
class BaseEvent:
    timestamp: datetime = field(default_factory=_now_ist)
    metadata: Dict[str, Any] = field(default_factory=dict)
    conversation_id: str | None = None


@dataclass(frozen=True)
class AgentStartedEvent(BaseEvent):
    session_id: str
    user_id: int
    prompt: str


@dataclass(frozen=True)
class AgentRunningEvent(BaseEvent):
    session_id: str
    user_id: int
    prompt: str


@dataclass(frozen=True)
class ToolExecutionEvent(BaseEvent):
    session_id: str
    tool_name: str
    arguments: Dict[str, Any] = field(default_factory=dict)
    server: str | None = None
    output: str | None = None


@dataclass(frozen=True)
class AgentCompletedEvent(BaseEvent):
    session_id: str
    user_id: int
    prompt: str
    output: str | None = None


@dataclass(frozen=True)
class AgentErrorEvent(BaseEvent):
    session_id: str
    error_message: str
