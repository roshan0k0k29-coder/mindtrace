import os
from pathlib import Path

from celery import Celery
from kombu import Queue

try:
    from dotenv import load_dotenv
except ModuleNotFoundError as exc:
    raise ModuleNotFoundError(
        "Environment support is missing. Install dependencies with "
        "'python3 -m pip install -r worker/requirements.txt'"
    ) from exc

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

broker_url = os.getenv("CELERY_BROKER_URL", "redis://localhost:6379/0")
result_backend = os.getenv("CELERY_RESULT_BACKEND", "redis://localhost:6379/1")

app = Celery(
    "mindtrace",
    broker=broker_url,
    backend=result_backend,
    include=["worker.tasks"],
)
app.conf.update(
    task_default_queue="parse",
    task_queues=(Queue("parse"), Queue("score"), Queue("llm")),
    task_routes={
        "worker.tasks.parse_job": {"queue": "parse"},
        "worker.tasks.score_batch": {"queue": "score"},
        "worker.tasks.analyze_job": {"queue": "llm"},
    },
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_track_started=True,
    worker_prefetch_multiplier=1,
    broker_connection_retry_on_startup=True,
    broker_transport_options={"visibility_timeout": 3600},
    result_backend_transport_options={"visibility_timeout": 3600},
    result_expires=86400,
)
