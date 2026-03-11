from __future__ import annotations

import json
import re
from typing import TYPE_CHECKING, Any

from agent.context.context_builder import ContextBuilder
from agent.hooks.model import HookDenied, HookEvent
from agent.hooks.runner import HookRunner
from agent.runner.agent_loop import AgentLoop, AgentToolHandler
from agent.runner.agents import AGENT_REGISTRY, agent_tool_specs
from agent.runner.delegation import run_specialist
from agent.skills.route_prompt import ROUTE_PROMPT
from agent.skills.skill_loader import SkillLoader
from agent.utils.schemas import ContextRequest, RouteDecision
from common.logging import get_logger, setup_logging
from infrastructure.mcp.client import MCPClient, MCPClientError, MCPTool

if TYPE_CHECKING:
    from apps.api.schemas import RequestContext

setup_logging()
logger = get_logger(__name__)

MCP_SERVERS = ("data", "risk", "operations", "monitoring", "model")
_TOOL_NAME = re.compile(r"`([A-Za-z_][A-Za-z0-9_]*)`")

MANAGER_INSTRUCTIONS = """
You are the orchestrator. Answer the user using the conversation context below.
You may call specialist agents as tools when their expertise is needed:
- analysis_agent: runs, failures, approvals, operations, monitoring, profile data
- model_agent: recent model calls and per-agent usage counts

Call a specialist only when it helps. You may call none, one, or both.
If you can answer without specialists, return the answer with no tool call.
Never invent data that a specialist did not return. You write the final answer.
""".strip()

SKILL_EXECUTION_INSTRUCTIONS = """
You are the execution agent. Answer the user's request using the supplied context
and the tools you are given. Call a tool when the skill instructions name one.
Do not invent data that a tool did not return.
""".strip()


def mcp_clients_for_gateway(gateway_url: str) -> dict[str, MCPClient]:
    base = gateway_url.removesuffix("/mcp").rstrip("/")
    return {name: MCPClient(f"{base}/{name}/mcp") for name in MCP_SERVERS}


class AgentOrchestrator:

    def __init__(
        self,
        agent_loop: AgentLoop,
        skill_loader: SkillLoader,
        context_builder: ContextBuilder,
        mcp_clients: dict[str, MCPClient],
        hooks: HookRunner | None = None,
    ):
        self.agent_loop = agent_loop
        self.skill_loader = skill_loader
        self.context_builder = context_builder
        self.mcp_clients = mcp_clients
        self.hooks = hooks or HookRunner()

    async def run(self, ctx: RequestContext) -> str:
        logger.info("Agent run start")

        decision = self.hooks.on_run_start(ctx)
        if decision.denied:
            raise HookDenied(decision.reason, HookEvent.RUN_START)

        route = self._select_route(ctx)
        route = self._prefer_skill(route)
        logger.info(
            "route mode=%s skills=%s agents=%s reason=%s",
            route.mode, route.skills, route.agents, route.reason,
        )

        base_context = self._build_context(ctx.user_id, ctx.session_id, ctx.message)

        if route.mode == "skill" and route.skills:
            return await self._run_skill_path(ctx, base_context, route.skills)
        if route.mode == "agent" and route.agents:
            return await self._run_agent_path(ctx, base_context, route.agents)
        return await self._run_direct(ctx, base_context)

    def _select_route(self, ctx: RequestContext) -> RouteDecision:
        skill_descriptions = "\n".join(
            f"- {name}: {skill['description']}"
            for name, skill in self.skill_loader.skill_catalog.items()
        )
        agent_descriptions = "\n".join(
            f"- {spec.tool_name}: {spec.description}"
            for spec in AGENT_REGISTRY.values()
        )
        prompt = ROUTE_PROMPT.format(
            user_prompt=ctx.message,
            skill_descriptions=skill_descriptions or "- None",
            agent_descriptions=agent_descriptions or "- None",
        )
        raw = self.agent_loop.run_once(prompt, ctx)
        return self._parse_route(raw)

    @staticmethod
    def _prefer_skill(route: RouteDecision) -> RouteDecision:
        """If both skills and agents were chosen, keep only the skill path."""
        skills = [name for name in route.skills if isinstance(name, str) and name.strip()]
        agents = [
            name for name in route.agents
            if isinstance(name, str) and name.strip() in AGENT_REGISTRY
        ]
        if skills:
            return route.model_copy(update={
                "mode": "skill",
                "skills": skills,
                "agents": [],
            })
        if agents:
            return route.model_copy(update={
                "mode": "agent",
                "skills": [],
                "agents": agents,
            })
        return route.model_copy(update={"mode": "direct", "skills": [], "agents": []})

    async def _run_skill_path(
        self,
        ctx: RequestContext,
        base_context: str,
        skill_names: list[str],
    ) -> str:
        known = [
            name for name in skill_names
            if name in self.skill_loader.skill_catalog
        ]
        if not known:
            logger.info("no known skills after filter; falling back to direct")
            return await self._run_direct(ctx, base_context)

        skill_bodies = self.skill_loader.load_specific_skills(known)
        allowed_tools = await self._tools_for_skill_bodies(skill_bodies)
        logger.info("skill path skills=%s tools=%s", known, [t.name for _, t in allowed_tools])

        prompt = "\n\n".join([
            SKILL_EXECUTION_INSTRUCTIONS,
            "Selected skill names:\n" + "\n".join(f"- {name}" for name in known),
            "Selected skill instructions:\n" + "\n\n".join(skill_bodies),
            "Application context:\n" + base_context,
        ])
        return await self.agent_loop.run(prompt, allowed_tools, self.mcp_clients, ctx)

    async def _run_agent_path(
        self,
        ctx: RequestContext,
        base_context: str,
        agent_names: list[str],
    ) -> str:
        selected = [name for name in agent_names if name in AGENT_REGISTRY]
        if not selected:
            return await self._run_direct(ctx, base_context)

        agent_tools: dict[str, AgentToolHandler] = {
            name: self._specialist_handler(name, ctx)
            for name in selected
        }
        extra_tools = [
            spec for spec in agent_tool_specs()
            if spec["name"] in agent_tools
        ]
        prompt = f"{MANAGER_INSTRUCTIONS}\n\nApplication context:\n{base_context}"
        logger.info("agent path agents=%s", selected)
        return await self.agent_loop.run(
            prompt,
            allowed_tools=[],
            mcp_clients=self.mcp_clients,
            ctx=ctx,
            agent_tools=agent_tools,
            extra_tools=extra_tools,
        )

    async def _run_direct(self, ctx: RequestContext, base_context: str) -> str:
        prompt = (
            "Answer the user from the conversation context. "
            "Do not invent tool data.\n\n"
            f"Application context:\n{base_context}"
        )
        return await self.agent_loop.run(prompt, [], self.mcp_clients, ctx)

    def _specialist_handler(self, tool_name: str, ctx: RequestContext) -> AgentToolHandler:
        spec = AGENT_REGISTRY[tool_name]

        async def handler(arguments: dict[str, Any]) -> str:
            query = arguments.get("query")
            if not isinstance(query, str) or not query.strip():
                return f"{tool_name} requires a non-empty query string."
            logger.info("manager calling specialist=%s", tool_name)
            return await run_specialist(
                spec,
                query,
                ctx,
                self.agent_loop,
                self.mcp_clients,
            )

        return handler

    async def _tools_for_skill_bodies(
        self,
        skill_bodies: list[str],
    ) -> list[tuple[str, MCPTool]]:
        allowed = self._tool_names(skill_bodies)
        if not allowed:
            return []
        found: list[tuple[str, MCPTool]] = []
        for server, client in self.mcp_clients.items():
            try:
                tools = await client.list_tools()
            except MCPClientError as exc:
                logger.info("mcp server %s unavailable: %s", server, exc)
                continue
            found.extend((server, tool) for tool in tools if tool.name in allowed)
        return found

    @staticmethod
    def _tool_names(skill_instructions: list[str]) -> set[str]:
        names: set[str] = set()
        for text in skill_instructions:
            names.update(_TOOL_NAME.findall(text))
        return names

    def _build_context(self, user_id: int, session_id: str, prompt: str) -> str:
        return self.context_builder.build(
            ContextRequest(user_id=user_id, session_id=session_id, prompt=prompt)
        )

    @staticmethod
    def _parse_route(raw_response: str) -> RouteDecision:
        try:
            payload: Any = json.loads(_json_object(raw_response))
            return RouteDecision.model_validate(payload)
        except Exception as exc:
            raise ValueError("Router returned an invalid route schema") from exc


def _json_object(raw_response: str) -> str:
    candidate = raw_response.strip()
    if candidate.startswith("```"):
        candidate = candidate.split("\n", 1)[1] if "\n" in candidate else ""
        if candidate.rstrip().endswith("```"):
            candidate = candidate.rstrip()[:-3].strip()
    return candidate
