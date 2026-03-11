from __future__ import annotations

import json
from typing import TYPE_CHECKING, Any, Protocol
import anyio
from agent.hooks.model import HookDenied, HookEvent, ToolCall, ToolOutput
from agent.hooks.runner import HookRunner
from common.logging import get_logger
from infrastructure.llm.client import LLMClient
from infrastructure.mcp.client import MCPClient, MCPClientError, MCPTool

if TYPE_CHECKING:
    from apps.api.schemas import RequestContext

logger = get_logger(__name__)

MAX_TOOL_ROUNDS = 2


class AgentToolHandler(Protocol):
    async def __call__(self, arguments: dict[str, Any]) -> str: ...


class AgentLoop:

    def __init__(self, llm_client: LLMClient, hooks: HookRunner | None = None):
        self.llm_client = llm_client
        self.hooks = hooks or HookRunner()

    def run_once(self, prompt: str, ctx: RequestContext) -> str:
        return self._call_model(ctx, prompt).output_text

    async def run(
        self,
        prompt: str,
        allowed_tools: list[tuple[str, MCPTool]],
        mcp_clients: dict[str, MCPClient],
        ctx: RequestContext,
        *,
        agent_tools: dict[str, AgentToolHandler] | None = None,
        extra_tools: list[dict[str, Any]] | None = None,
    ) -> str:
        tool_specs, tool_lookup = self._function_tools(allowed_tools)
        if extra_tools:
            tool_specs = [*tool_specs, *extra_tools]
        tools = tool_specs or None
        handlers = agent_tools or {}
        model_input: str | list[dict[str, Any]] = prompt
        previous_response_id: str | None = None
        response = None

        for _ in range(MAX_TOOL_ROUNDS):
            response = self._call_model(ctx, model_input, tools, previous_response_id)
            calls = [
                item for item in (response.output or [])
                if getattr(item, "type", None) == "function_call"
            ]
            if not calls:
                return self._final_answer(ctx, response.output_text)

            logger.info(f"tool_calls: {[call.name for call in calls]}")
            model_input = []
            for call in calls:
                model_input.append(
                    await self._execute_call(call, tool_lookup, mcp_clients, ctx, handlers)
                )
            previous_response_id = response.id

        text = "" if response is None else response.output_text
        return self._final_answer(ctx, text or "Tool call limit reached before a final answer.")

    def _call_model(
        self,
        ctx: RequestContext,
        model_input: str | list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
        previous_response_id: str | None = None,
    ) -> Any:
        decision = self.hooks.before_model(ctx, model_input)
        if decision.denied:
            raise HookDenied(decision.reason, HookEvent.BEFORE_MODEL)
        try:
            return self.llm_client.run_model(
                decision.value,
                tools=tools,
                previous_response_id=previous_response_id,
            )
        except Exception as exc:
            self.hooks.model_failure(ctx, exc)
            raise

    def _final_answer(self, ctx: RequestContext, text: str) -> str:
        decision = self.hooks.after_model(ctx, text)
        if decision.denied:
            raise HookDenied(decision.reason, HookEvent.AFTER_MODEL)
        return decision.value

    async def _execute_call(
        self,
        call: Any,
        tool_lookup: dict[str, tuple[str, str]],
        mcp_clients: dict[str, MCPClient],
        ctx: RequestContext,
        agent_tools: dict[str, AgentToolHandler],
    ) -> dict[str, str]:
        if call.name in agent_tools:
            output = await self._run_agent_tool(ctx, call.name, getattr(call, "arguments", None), agent_tools)
        else:
            target = tool_lookup.get(call.name)
            if target is None:
                output = f"Tool {call.name} is not allowed."
            else:
                output = await self._run_tool(
                    ctx, target, getattr(call, "arguments", None), mcp_clients
                )
        return {
            "type": "function_call_output",
            "call_id": call.call_id,
            "output": output,
        }

    async def _run_agent_tool(
        self,
        ctx: RequestContext,
        name: str,
        raw_arguments: Any,
        agent_tools: dict[str, AgentToolHandler],
    ) -> str:
        arguments = self._arguments(raw_arguments)
        if arguments is None:
            return "Tool arguments were not valid JSON."

        decision = self.hooks.before_tool(
            ctx, ToolCall(name=name, server="agent", arguments=arguments)
        )
        if decision.denied:
            return f"{name} was blocked: {decision.reason}"
        tool_call: ToolCall = decision.value

        try:
            output = await agent_tools[name](tool_call.arguments)
        except Exception as exc:
            return f"{name} failed: {exc}"

        decision = self.hooks.after_tool(ctx, ToolOutput(call=tool_call, output=output))
        if decision.denied:
            return f"{name} output was blocked: {decision.reason}"
        return decision.value.output

    async def _run_tool(
        self,
        ctx: RequestContext,
        target: tuple[str, str],
        raw_arguments: Any,
        mcp_clients: dict[str, MCPClient],
    ) -> str:
        server, tool_name = target
        client = mcp_clients.get(server)
        arguments = self._arguments(raw_arguments)
        if client is None:
            return f"No MCP client for server {server}."
        if arguments is None:
            return "Tool arguments were not valid JSON."

        decision = self.hooks.before_tool(
            ctx, ToolCall(name=tool_name, server=server, arguments=arguments)
        )
        if decision.denied:
            return f"{server}.{tool_name} was blocked: {decision.reason}"
        tool_call: ToolCall = decision.value

        try:
            result = await client.call_tool(tool_call.name, tool_call.arguments)
        except MCPClientError as exc:
            return f"{server}.{tool_name} failed: {exc}"
        payload = result.structured_content if result.structured_content is not None else result.content
        output = json.dumps(payload, default=str)

        decision = self.hooks.after_tool(ctx, ToolOutput(call=tool_call, output=output))
        if decision.denied:
            return f"{server}.{tool_name} output was blocked: {decision.reason}"
        return decision.value.output

    @staticmethod
    def _arguments(raw: Any) -> dict[str, Any] | None:
        if raw is None or raw == "":
            return {}
        if isinstance(raw, dict):
            return raw
        if not isinstance(raw, str):
            return None
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError:
            return None
        if not isinstance(parsed, dict):
            return None
        return parsed

    @staticmethod
    def _function_tools(
        allowed_tools: list[tuple[str, MCPTool]],
    ) -> tuple[list[dict[str, Any]], dict[str, tuple[str, str]]]:
        names = [tool.name for _, tool in allowed_tools]
        duplicated = {name for name in names if names.count(name) > 1}
        specs: list[dict[str, Any]] = []
        lookup: dict[str, tuple[str, str]] = {}
        for server, tool in allowed_tools:
            function_name = f"{server}__{tool.name}" if tool.name in duplicated else tool.name
            lookup[function_name] = (server, tool.name)
            parameters = tool.input_schema or {"type": "object", "properties": {}}
            if "type" not in parameters:
                parameters = {"type": "object", **parameters}
            specs.append({
                "type": "function",
                "name": function_name,
                "description": tool.description or tool.name,
                "parameters": parameters,
            })
        return specs, lookup


if __name__ == "__main__":
    from apps.api.schemas import RequestContext
    from datetime import datetime

    now = datetime.now()
    demo_ctx = RequestContext(
        user_id=0,
        message="What are my personal details?",
        message_id="demo",
        attachment_flag=False,
        mode_type="agent",
        session_id="demo-session",
        run_id="demo-run",
        created_at=now,
        started_at=now,
        user_role=frozenset({"user"}),
    )
    agent_loop = AgentLoop(LLMClient())
    print(anyio.run(agent_loop.run, demo_ctx.message, [], {}, demo_ctx))
