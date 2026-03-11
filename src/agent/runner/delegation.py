from __future__ import annotations

from typing import TYPE_CHECKING

from agent.runner.agents import AgentSpec
from common.logging import get_logger
from infrastructure.mcp.client import MCPClient, MCPClientError, MCPTool

if TYPE_CHECKING:
    from agent.runner.agent_loop import AgentLoop
    from apps.api.schemas import RequestContext

logger = get_logger(__name__)


async def run_specialist(
    spec: AgentSpec,
    query: str,
    ctx: RequestContext,
    agent_loop: AgentLoop,
    mcp_clients: dict[str, MCPClient],
) -> str:
    """Run one specialist with only its MCP servers. No nested agent-tools."""
    allowed_tools = await _tools_for_servers(spec.mcp_servers, mcp_clients)
    logger.info(
        "specialist start name=%s tools=%s",
        spec.tool_name,
        [tool.name for _, tool in allowed_tools],
    )
    prompt = (
        f"{spec.instructions}\n\n"
        f"Manager query:\n{query.strip() or '(empty)'}"
    )
    # Nested loop: MCP tools only, so specialists cannot call each other.
    return await agent_loop.run(prompt, allowed_tools, mcp_clients, ctx)


async def _tools_for_servers(
    servers: tuple[str, ...],
    mcp_clients: dict[str, MCPClient],
) -> list[tuple[str, MCPTool]]:
    found: list[tuple[str, MCPTool]] = []
    for server in servers:
        client = mcp_clients.get(server)
        if client is None:
            logger.info("mcp server %s has no client", server)
            continue
        try:
            tools = await client.list_tools()
        except MCPClientError as exc:
            logger.info("mcp server %s unavailable: %s", server, exc)
            continue
        found.extend((server, tool) for tool in tools)
    return found
