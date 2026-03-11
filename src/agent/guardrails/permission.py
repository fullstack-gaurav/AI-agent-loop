from __future__ import annotations

from collections.abc import Mapping

from agent.hooks.model import BaseHook, HookDecision, ToolCall

_AGENT_TOOLS = frozenset({"analysis_agent", "model_agent"})

_MCP_TOOLS = frozenset({
    "personal_detail",
    "failed_runs",
    "paused_runs",
    "latest_run_status",
    "recent_runs",
    "service_health",
    "list_recent_model_calls",
    "count_calls_by_agent",
    "list_messages",
    "get_run_events",
    "get_run_checkpoint",
})

_ALL_TOOLS = _AGENT_TOOLS | _MCP_TOOLS

# Roles come from RequestContext.user_role. A role missing here has no tools.
# Users may call specialist agents; nested MCP tools those agents use are allowed too.
ROLE_TOOLS: Mapping[str, frozenset[str]] = {
    "user": _ALL_TOOLS,
    "admin": _ALL_TOOLS,
    "assistant": frozenset(),
}


class ToolPermission(BaseHook):

    def __init__(self, role_tools: Mapping[str, frozenset[str]] = ROLE_TOOLS):
        self.role_tools = role_tools

    def on_run_start(self, ctx, value=None) -> HookDecision:
        if not ctx.user_role & self.role_tools.keys():
            return HookDecision.deny("Role is not permitted to run the agent")
        return HookDecision.allow()

    def before_tool(self, ctx, value: ToolCall) -> HookDecision:
        allowed: set[str] = set()
        for role in ctx.user_role:
            allowed |= self.role_tools.get(role, frozenset())
        if value.name not in allowed:
            return HookDecision.deny(f"Tool {value.name!r} is not permitted for this role", value)
        return HookDecision.allow(value)
