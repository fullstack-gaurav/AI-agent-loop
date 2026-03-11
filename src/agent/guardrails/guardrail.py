from __future__ import annotations

from agent.hooks.model import BaseHook, HookDecision

MAX_PROMPT_CHARS = 8000
MAX_ANSWER_CHARS = 8000


class Guardrail(BaseHook):
    """Input and output limits. Policy lives here; the loop only calls the stages."""

    def __init__(self, max_prompt_chars: int = MAX_PROMPT_CHARS, max_answer_chars: int = MAX_ANSWER_CHARS):
        self.max_prompt_chars = max_prompt_chars
        self.max_answer_chars = max_answer_chars

    def on_request_received(self, ctx, value: str) -> HookDecision:
        if not value.strip():
            return HookDecision.deny("Message must not be empty", value)
        if len(value) > self.max_prompt_chars:
            return HookDecision.deny(f"Message exceeds {self.max_prompt_chars} characters", value)
        return HookDecision.allow(value)

    def after_model(self, ctx, value: str) -> HookDecision:
        if not value.strip():
            return HookDecision.deny("Model returned an empty answer", value)
        if len(value) > self.max_answer_chars:
            return HookDecision.modify(value[: self.max_answer_chars], "answer truncated")
        return HookDecision.allow(value)
