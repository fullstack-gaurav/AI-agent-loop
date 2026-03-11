from __future__ import annotations

from typing import TYPE_CHECKING, Any

from agent.hooks.model import (
    BaseHook,
    HookAction,
    HookDecision,
    HookEvent,
    ToolCall,
    ToolOutput,
)
from common.logging import get_logger

if TYPE_CHECKING:
    from apps.api.schemas import RequestContext

logger = get_logger(__name__)


class HookRunner:

    def __init__(self, hooks: list[BaseHook] | None = None):
        self.hooks = list(hooks or [])

    def on_request_received(self, ctx: RequestContext, message: str) -> HookDecision:
        return self._run(HookEvent.REQUEST_RECEIVED, ctx, message)

    def on_run_start(self, ctx: RequestContext) -> HookDecision:
        return self._run(HookEvent.RUN_START, ctx, None)

    def before_model(self, ctx: RequestContext, model_input: Any) -> HookDecision:
        return self._run(HookEvent.BEFORE_MODEL, ctx, model_input)

    def after_model(self, ctx: RequestContext, answer: str) -> HookDecision:
        return self._run(HookEvent.AFTER_MODEL, ctx, answer)

    def before_tool(self, ctx: RequestContext, call: ToolCall) -> HookDecision:
        return self._run(HookEvent.BEFORE_TOOL, ctx, call)

    def after_tool(self, ctx: RequestContext, output: ToolOutput) -> HookDecision:
        return self._run(HookEvent.AFTER_TOOL, ctx, output)

    def model_failure(self, ctx: RequestContext, error: BaseException) -> None:
        for hook in self.hooks:
            try:
                hook.model_failure(ctx, error)
            except Exception:
                logger.exception("Hook %s.model_failure failed", type(hook).__name__)

    def _run(self, event: HookEvent, ctx: RequestContext, value: Any) -> HookDecision:
        current = value
        modified = False
        for hook in self.hooks:
            name = type(hook).__name__
            try:
                decision = getattr(hook, event.value)(ctx, current)
            except Exception:
                logger.exception("Hook %s.%s failed", name, event.value)
                if hook.fail_closed:
                    return HookDecision.deny(f"{name} failed", current)
                continue

            if decision.action is HookAction.DENY:
                logger.info(
                    "hook denied stage=%s hook=%s run_id=%s reason=%s",
                    event.value, name, ctx.run_id, decision.reason,
                )
                return HookDecision.deny(decision.reason, current)
            if decision.action is HookAction.MODIFY:
                logger.info(
                    "hook modified stage=%s hook=%s run_id=%s reason=%s",
                    event.value, name, ctx.run_id, decision.reason,
                )
                current = decision.value
                modified = True

        return HookDecision.modify(current) if modified else HookDecision.allow(current)
