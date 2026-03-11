from celery.result import AsyncResult

from evals.pipeline import EvalPipeline
from infrastructure.celery.celery_app import celery_app

EVALUATE_TURN = "evals.evaluate_turn"


@celery_app.task(name=EVALUATE_TURN)
def evaluate_turn(
    prompt: str,
    response: str,
    run_id: str,
    message_id: str,
) -> dict:
    return EvalPipeline().run(prompt, response, run_id=run_id, message_id=message_id)


def enqueue_evaluate_turn(
    prompt: str,
    response: str,
    run_id: str,
    message_id: str,
) -> AsyncResult:
    return celery_app.send_task(
        EVALUATE_TURN,
        args=[prompt, response, run_id, message_id],
    )
