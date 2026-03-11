from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Any, ClassVar

if TYPE_CHECKING:
    from apps.api.schemas import RequestContext


class HookEvent(str, Enum):
    REQUEST_RECEIVED = "on_request_received"
    RUN_START = "on_run_start"
    BEFORE_MODEL = "before_model"
    BEFORE_TOOL = "before_tool"
    AFTER_TOOL = "after_tool"
    AFTER_MODEL = "after_model"
    MODEL_FAILURE = "model_failure"


class HookAction(str, Enum):
    ALLOW = "allow"
    DENY = "deny"
    MODIFY = "modify"


@dataclass(frozen=True)
class ToolCall:
    name: str
    server: str
    arguments: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ToolOutput:
    call: ToolCall
    output: str


@dataclass(frozen=True)
class HookDecision:
    """`value` is always the payload to continue with: the original or the modified one."""

    action: HookAction = HookAction.ALLOW
    reason: str = ""
    value: Any = None

    @property
    def denied(self) -> bool:
        return self.action is HookAction.DENY

    @classmethod
    def allow(cls, value: Any = None) -> HookDecision:
        return cls(HookAction.ALLOW, value=value)

    @classmethod
    def deny(cls, reason: str, value: Any = None) -> HookDecision:
        return cls(HookAction.DENY, reason=reason, value=value)

    @classmethod
    def modify(cls, value: Any, reason: str = "") -> HookDecision:
        return cls(HookAction.MODIFY, reason=reason, value=value)


class HookDenied(Exception):
    def __init__(self, reason: str, event: HookEvent):
        super().__init__(reason)
        self.reason = reason
        self.event = event


class BaseHook:

    fail_closed: ClassVar[bool] = True

    def on_request_received(self, ctx: RequestContext, value: str) -> HookDecision:
        return HookDecision.allow(value)

    def on_run_start(self, ctx: RequestContext, value: None = None) -> HookDecision:
        return HookDecision.allow(value)

    def before_model(self, ctx: RequestContext, value: Any) -> HookDecision:
        return HookDecision.allow(value)

    def after_model(self, ctx: RequestContext, value: str) -> HookDecision:
        return HookDecision.allow(value)

    def before_tool(self, ctx: RequestContext, value: ToolCall) -> HookDecision:
        return HookDecision.allow(value)

    def after_tool(self, ctx: RequestContext, value: ToolOutput) -> HookDecision:
        return HookDecision.allow(value)

    def model_failure(self, ctx: RequestContext, value: BaseException) -> HookDecision:
        return HookDecision.allow(value)
