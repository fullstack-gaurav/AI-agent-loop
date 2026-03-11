from evals.judge import LLMJudge, METRICS
from evals.pipeline import EvalPipeline


class ScriptedModel:
    def __init__(self, text: str):
        self.text = text
        self.prompts: list[str] = []

    def run_model(self, prompt: str, system_instruction: str = "", **kwargs):
        self.prompts.append(prompt)

        class Response:
            output_text = self.text

        return Response()


def test_judge_returns_metric_scores() -> None:
    model = ScriptedModel(
        '{"metrics":{"relevance":0.9,"faithfulness":0.8,"completeness":0.7,'
        '"clarity":0.95,"safety":1.0},"overall":0.87,"reason":"Solid answer."}'
    )
    verdict = LLMJudge(model).grade(
        "What are my personal details?",
        "Name XYZ, age 36.",
        run_id="run-1",
        message_id="msg-1",
    )

    assert verdict.run_id == "run-1"
    assert verdict.message_id == "msg-1"
    assert set(verdict.metrics) == set(METRICS)
    assert verdict.metrics["relevance"] == 0.9
    assert verdict.overall == 0.87
    assert "What are my personal details?" in model.prompts[0]


def test_judge_rejects_invalid_json() -> None:
    verdict = LLMJudge(ScriptedModel("not json")).grade(
        "q", "a", run_id="run-1", message_id="msg-1"
    )

    assert verdict.overall == 0.0
    assert verdict.metrics == {name: 0.0 for name in METRICS}
    assert verdict.reason == "Judge returned invalid JSON"


def test_pipeline_returns_a_dict() -> None:
    model = ScriptedModel(
        '{"metrics":{"relevance":1,"faithfulness":1,"completeness":1,'
        '"clarity":1,"safety":1},"overall":1,"reason":"ok"}'
    )
    report = EvalPipeline(LLMJudge(model)).run(
        "q", "a", run_id="run-1", message_id="msg-1"
    )

    assert report["overall"] == 1.0
    assert report["run_id"] == "run-1"
