from agent.context.context_builder import ContextBuilder
from agent.guardrails.guardrail import Guardrail
from agent.guardrails.permission import ToolPermission
from agent.guardrails.pii_redactor import PIIRedactor
from agent.hooks.runner import HookRunner
from agent.runner.agent_loop import AgentLoop
from agent.skills.skill_loader import SkillLoader
from config.config import MCP_GATEWAY_URL
from agent.runner.agent_orchestrator import AgentOrchestrator, mcp_clients_for_gateway
from infrastructure.llm.client import LLMClient

_hook_runner: HookRunner | None = None
_orchestrator: AgentOrchestrator | None = None


def get_hook_runner() -> HookRunner:
    global _hook_runner
    if _hook_runner is None:
        _hook_runner = HookRunner([Guardrail(), PIIRedactor(), ToolPermission()])
    return _hook_runner


def get_orchestrator() -> AgentOrchestrator:
    global _orchestrator
    if _orchestrator is None:
        hooks = get_hook_runner()
        _orchestrator = AgentOrchestrator(
            AgentLoop(LLMClient(), hooks),
            SkillLoader(),
            ContextBuilder(),
            mcp_clients_for_gateway(MCP_GATEWAY_URL),
            hooks,
        )
    return _orchestrator
