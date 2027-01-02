import math
import tempfile
import uuid
from pathlib import Path

import psycopg
from billiard.exceptions import WorkerLostError
from celery import Task, chord, group
from redis.exceptions import RedisError

from analysis.extraction_class import ChatExtractor
from db.connection import get_connection
from load_extracted_chats import load_folder
from worker.analyze import RetryableLLMError, analyze_pending
from worker.celery_app import app
from worker.rate_limit import SharedLLMRateLimitExceeded, acquire_llm_slot
from worker.score_pending import MODEL_NAME, score_message_batch

SCORE_GROUP_SIZE = 500
RETRYABLE_ERRORS = (
    psycopg.OperationalError,
    psycopg.InterfaceError,
    RedisError,
    RetryableLLMError,
)


def _validate_job_id(job_id):
    if not isinstance(job_id, int) or isinstance(job_id, bool) or job_id <= 0:
        raise ValueError("job_id must be a positive integer")


def _get_job(job_id):
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT j.status, j.stage, u.id, u.file_key, u.platform
            FROM jobs j
            JOIN uploads u ON u.id = j.upload_id
            WHERE j.id = %s
            """,
            (job_id,),
        ).fetchone()
    if row is None:
        raise LookupError(f"Job {job_id} does not exist")
    return row


def _mark_job_failed(job_id, error):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE jobs
            SET status = 'failed',
                error = %s,
                updated_at = now()
            WHERE id = %s AND status <> 'done'
            """,
            (str(error)[:2000], job_id),
        )


def _set_job_stage(job_id, stage, progress, total_messages=None):
    with get_connection() as conn:
        if total_messages is None:
            conn.execute(
                """
                UPDATE jobs
                SET status = 'running',
                    stage = %s,
                    progress = GREATEST(progress, %s),
                    error = NULL,
                    updated_at = now()
                WHERE id = %s AND status <> 'done'
                """,
                (stage, progress, job_id),
            )
        else:
            conn.execute(
                """
                UPDATE jobs
                SET status = 'running',
                    stage = %s,
                    progress = GREATEST(progress, %s),
                    total_messages = %s,
                    processed_messages = 0,
                    error = NULL,
                    updated_at = now()
                WHERE id = %s AND status <> 'done'
                """,
                (stage, progress, total_messages, job_id),
            )


def _count_user_messages(upload_id):
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT count(*)
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE c.upload_id = %s AND m.role = 'user'
            """,
            (upload_id,),
        ).fetchone()[0]


def _pending_message_ids(upload_id):
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT m.id
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE c.upload_id = %s
              AND m.role = 'user'
              AND NOT EXISTS (
                  SELECT 1 FROM sentiment_scores s
                  WHERE s.message_id = m.id AND s.model = %s
              )
            ORDER BY m.id
            """,
            (upload_id, MODEL_NAME),
        ).fetchall()
    return [row[0] for row in rows]


def _parse_upload(upload_id, file_key, platform):
    source = Path(file_key)
    if source.is_dir():
        return load_folder(source, upload_id=upload_id, platform=platform)
    if not source.is_file():
        raise FileNotFoundError(f"Upload source not found: {source}")

    with tempfile.TemporaryDirectory(prefix="mindtrace-parse-") as temp_dir:
        extracted_dir = Path(temp_dir)
        if (
            source.suffix.lower() in {".zip", ".json", ".html", ".tgz"}
            or source.name.lower().endswith(".tar.gz")
        ):
            ChatExtractor(platform).extract(source, extracted_dir)
        else:
            raise ValueError(f"Unsupported upload file type: {source.suffix or '(none)'}")
        return load_folder(extracted_dir, upload_id=upload_id, platform=platform)


def _update_score_progress(job_id, upload_id):
    with get_connection() as conn:
        total = conn.execute(
            """
            SELECT count(*)
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE c.upload_id = %s AND m.role = 'user'
            """,
            (upload_id,),
        ).fetchone()[0]
        processed = conn.execute(
            """
            SELECT count(*)
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            JOIN sentiment_scores s ON s.message_id = m.id AND s.model = %s
            WHERE c.upload_id = %s AND m.role = 'user'
            """,
            (MODEL_NAME, upload_id),
        ).fetchone()[0]
        progress = 15 if total == 0 else 15 + math.floor(65 * processed / total)
        conn.execute(
            """
            UPDATE jobs
            SET processed_messages = GREATEST(processed_messages, %s),
                progress = GREATEST(progress, %s),
                updated_at = now()
            WHERE id = %s AND status = 'running' AND stage = 'score'
            """,
            (processed, progress, job_id),
        )


def _assert_scoring_complete(upload_id):
    with get_connection() as conn:
        missing = conn.execute(
            """
            SELECT count(*)
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE c.upload_id = %s
              AND m.role = 'user'
              AND NOT EXISTS (
                  SELECT 1 FROM sentiment_scores s
                  WHERE s.message_id = m.id AND s.model = %s
              )
            """,
            (upload_id, MODEL_NAME),
        ).fetchone()[0]
    if missing:
        raise RuntimeError(f"Cannot analyse upload before scoring all messages ({missing} missing)")


def _update_llm_progress(job_id, completed_bundles, total_bundles):
    progress = (
        99
        if total_bundles == 0
        else 85 + math.floor(14 * completed_bundles / total_bundles)
    )
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE jobs
            SET progress = GREATEST(progress, %s),
                updated_at = now()
            WHERE id = %s AND status = 'running' AND stage = 'llm'
            """,
            (progress, job_id),
        )


def _mark_job_done(job_id):
    with get_connection() as conn:
        conn.execute(
            """
            UPDATE jobs
            SET status = 'done',
                stage = 'done',
                progress = 100,
                processed_messages = total_messages,
                error = NULL,
                updated_at = now()
            WHERE id = %s AND status <> 'done'
            """,
            (job_id,),
        )


def _chunks(values, size):
    for start in range(0, len(values), size):
        yield values[start:start + size]


class JobTask(Task):
    abstract = True

    def on_failure(self, exc, task_id, args, kwargs, einfo):
        if isinstance(exc, WorkerLostError):
            return
        job_id = kwargs.get("job_id")
        if job_id is None and args:
            job_id = args[0]
        if job_id is not None:
            _mark_job_failed(job_id, exc)


@app.task(
    bind=True,
    base=JobTask,
    name="worker.tasks.parse_job",
    queue="parse",
    max_retries=5,
    autoretry_for=RETRYABLE_ERRORS,
    retry_backoff=True,
    retry_jitter=True,
    acks_late=True,
    reject_on_worker_lost=True,
)
def parse_job(self, job_id):
    del self
    _validate_job_id(job_id)
    status, stage, upload_id, file_key, platform = _get_job(job_id)
    if status == "done" or stage == "done":
        return {"job_id": job_id, "status": "done"}
    if status == "failed":
        raise ValueError(f"Job {job_id} has failed; enqueue it again to retry")
    if stage == "llm":
        return {"job_id": job_id, "status": "llm"}

    if stage == "parse":
        _set_job_stage(job_id, "parse", 1)
        _parse_upload(upload_id, file_key, platform)
        total_messages = _count_user_messages(upload_id)
        _set_job_stage(job_id, "score", 15, total_messages=total_messages)

    message_ids = _pending_message_ids(upload_id)
    if not message_ids:
        analyze_job.apply_async(args=(job_id, upload_id), queue="llm")
        return {"job_id": job_id, "status": "llm"}

    score_tasks = [
        score_batch.s(job_id, upload_id, message_ids_group)
        for message_ids_group in _chunks(message_ids, SCORE_GROUP_SIZE)
    ]
    chord(group(score_tasks), analyze_job.si(job_id, upload_id)).apply_async()
    return {"job_id": job_id, "status": "scoring", "batches": len(score_tasks)}


@app.task(
    bind=True,
    base=JobTask,
    name="worker.tasks.score_batch",
    queue="score",
    max_retries=5,
    autoretry_for=RETRYABLE_ERRORS,
    retry_backoff=True,
    retry_jitter=True,
    acks_late=True,
    reject_on_worker_lost=True,
)
def score_batch(self, job_id, upload_id, message_ids):
    del self
    _validate_job_id(job_id)
    status, stage, job_upload_id, _, _ = _get_job(job_id)
    if upload_id != job_upload_id:
        raise ValueError("upload_id does not belong to this job")
    if status == "done" or stage in {"llm", "done"}:
        return 0
    if status == "failed":
        raise ValueError(f"Job {job_id} has failed")

    scored = score_message_batch(upload_id, message_ids)
    _update_score_progress(job_id, upload_id)
    return scored


@app.task(
    bind=True,
    base=JobTask,
    name="worker.tasks.analyze_job",
    queue="llm",
    max_retries=5,
    autoretry_for=RETRYABLE_ERRORS,
    retry_backoff=True,
    retry_jitter=True,
    acks_late=True,
    reject_on_worker_lost=True,
)
def analyze_job(self, job_id, upload_id):
    _validate_job_id(job_id)
    status, stage, job_upload_id, _, _ = _get_job(job_id)
    if upload_id != job_upload_id:
        raise ValueError("upload_id does not belong to this job")
    if status == "done" or stage == "done":
        return {"job_id": job_id, "status": "done"}
    if status == "failed":
        raise ValueError(f"Job {job_id} has failed")

    _assert_scoring_complete(upload_id)
    _set_job_stage(job_id, "llm", 85)

    def before_llm_request(model):
        if model == "fake":
            return
        try:
            acquire_llm_slot(model)
        except SharedLLMRateLimitExceeded as exc:
            raise self.retry(exc=exc, countdown=exc.retry_after, max_retries=10000)

    analyze_pending(
        upload_id=upload_id,
        job_id=job_id,
        before_llm_request=before_llm_request,
        on_bundle_complete=lambda completed, total: _update_llm_progress(
            job_id, completed, total
        ),
    )
    _mark_job_done(job_id)
    return {"job_id": job_id, "status": "done"}


def enqueue_job(job_id):
    _validate_job_id(job_id)
    task_id = str(uuid.uuid4())
    with get_connection() as conn:
        row = conn.execute(
            """
            UPDATE jobs
            SET status = 'running',
                stage = 'parse',
                progress = 1,
                total_messages = 0,
                processed_messages = 0,
                error = NULL,
                updated_at = now()
            WHERE id = %s AND status = 'queued'
            RETURNING id
            """,
            (job_id,),
        ).fetchone()
        if row is None:
            existing = conn.execute(
                "SELECT status FROM jobs WHERE id = %s",
                (job_id,),
            ).fetchone()
            if existing is None:
                raise LookupError(f"Job {job_id} does not exist")
            if existing[0] in {"running", "done"}:
                return None
            raise ValueError(f"Job {job_id} is not queued")
        result = parse_job.apply_async(
            args=(job_id,),
            task_id=task_id,
            queue="parse",
        )
    return result.id
