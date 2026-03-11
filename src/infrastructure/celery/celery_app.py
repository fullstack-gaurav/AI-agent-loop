from celery import Celery

from config.config import CELERY_BROKER_URL, CELERY_RESULT_BACKEND, REDIS_URL


def redis_database(url: str, database: int) -> str:
    """Same Redis server, a different database number.

    Conversation streams use database 0. Celery must not share it, or its
    keys and a stream flush can delete each other.
    """
    if "://" not in url:
        return url
    scheme, rest = url.split("://", 1)
    if "/" not in rest:
        return f"{url}/{database}"
    head, tail = rest.rsplit("/", 1)
    if tail.isdigit():
        return f"{scheme}://{head}/{database}"
    return f"{url}/{database}"


celery_app = Celery(
    "orator",
    broker=CELERY_BROKER_URL or redis_database(REDIS_URL, 1),
    backend=CELERY_RESULT_BACKEND or redis_database(REDIS_URL, 2),
)
celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Kolkata",
    enable_utc=True,
    task_track_started=True,
    task_acks_late=True,
    task_soft_time_limit=60,
    task_time_limit=90,
    worker_prefetch_multiplier=1,
)

import evals.tasks  # noqa: E402  registers the tasks on this app
