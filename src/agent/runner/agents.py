from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AgentSpec:
    """Specialist agent exposed to the manager as a function tool."""

    tool_name: str
    description: str
    instructions: str
    mcp_servers: tuple[str, ...]


ANALYSIS_AGENT = AgentSpec(
    tool_name="analysis_agent",
    description=(
        "Analyze runs, failures, approvals, operations status, service health, "
        "and user profile data. Pass a focused query for this specialist."
    ),
    instructions=(
        "You are the analysis specialist. Use only the tools you are given. "
        "Answer the manager's query with facts from those tools. "
        "Do not invent data. If a tool fails or returns nothing, say so."
    ),
    mcp_servers=("data", "risk", "operations", "monitoring"),
)

MODEL_AGENT = AgentSpec(
    tool_name="model_agent",
    description=(
        "Inspect recent model calls and how many calls each agent has made. "
        "Pass a focused query for this specialist."
    ),
    instructions=(
        "You are the model-usage specialist. Use only the tools you are given. "
        "Answer the manager's query with facts from those tools. "
        "Do not invent data. If a tool fails or returns nothing, say so."
    ),
    mcp_servers=("model",),
)

AGENT_REGISTRY: dict[str, AgentSpec] = {
    ANALYSIS_AGENT.tool_name: ANALYSIS_AGENT,
    MODEL_AGENT.tool_name: MODEL_AGENT,
}


def agent_tool_specs() -> list[dict]:
    """OpenAI function-tool schemas for every registered specialist."""
    return [
        {
            "type": "function",
            "name": spec.tool_name,
            "description": spec.description,
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Focused question for this specialist",
                    },
                },
                "required": ["query"],
                "additionalProperties": False,
            },
        }
        for spec in AGENT_REGISTRY.values()
    ]
