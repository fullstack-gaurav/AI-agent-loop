from typing import Any

from evals.judge import LLMJudge


class EvalPipeline:
    def __init__(self, judge: LLMJudge | None = None):
        self.judge = judge or LLMJudge()

    def run(
        self,
        prompt: str,
        response: str,
        *,
        run_id: str,
        message_id: str,
    ) -> dict[str, Any]:
        return self.judge.grade(
            prompt,
            response,
            run_id=run_id,
            message_id=message_id,
        ).as_dict()
