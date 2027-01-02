import io
import json
import tempfile
import tarfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, call, patch

from billiard.exceptions import WorkerLostError
from worker import tasks
from worker.celery_app import app
from worker.rate_limit import SharedLLMRateLimitExceeded, acquire_llm_slot


class CeleryTaskTests(unittest.TestCase):
    def test_parse_upload_normalizes_json_and_zip_exports(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            chatgpt_file = temp / "chatgpt.json"
            chatgpt_file.write_text(
                json.dumps(
                    [
                        {
                            "conversation_id": "chatgpt-1",
                            "messages": [
                                {"author": {"role": "user"}, "content": {"parts": ["Question"]}}
                            ],
                        }
                    ]
                ),
                encoding="utf-8",
            )
            activity_html = (
                '<div class="outer-cell">'
                '<div class="mdl-typography--body-1">Prompted Question</div>'
                '<div class="mdl-typography--caption">13 Feb 2026, 10:20:42 WET</div>'
                "</div>"
            ).encode("utf-8")
            gemini_file = temp / "gemini.tgz"
            with tarfile.open(gemini_file, "w:gz") as archive:
                member = tarfile.TarInfo(
                    "Takeout/My Activity/Gemini Apps/My Activity.html"
                )
                member.size = len(activity_html)
                archive.addfile(member, io.BytesIO(activity_html))

            for source, platform in ((chatgpt_file, "chatgpt"), (gemini_file, "gemini")):
                with self.subTest(platform=platform):
                    def load_and_inspect(extracted_dir, upload_id, platform):
                        files = list(Path(extracted_dir).glob("*.json"))
                        self.assertEqual(len(files), 1)
                        normalized = json.loads(files[0].read_text(encoding="utf-8"))
                        self.assertEqual(normalized["messages"][0]["role"], "user")
                        self.assertEqual(normalized["messages"][0]["content"], "Question")
                        return 1, 1, 0

                    with patch.object(tasks, "load_folder", side_effect=load_and_inspect):
                        self.assertEqual(tasks._parse_upload(7, source, platform), (1, 1, 0))

    def test_queues_are_separate_and_tasks_are_late_acked(self):
        self.assertEqual(
            {queue.name for queue in app.conf.task_queues},
            {"parse", "score", "llm"},
        )
        for task in (tasks.parse_job, tasks.score_batch, tasks.analyze_job):
            self.assertTrue(task.acks_late)
            self.assertTrue(task.reject_on_worker_lost)
            self.assertEqual(task.max_retries, 5)

    def test_message_groups_are_capped_at_500(self):
        batches = list(tasks._chunks(list(range(1001)), tasks.SCORE_GROUP_SIZE))
        self.assertEqual([len(batch) for batch in batches], [500, 500, 1])

    def test_redelivered_parse_resumes_scoring_without_reparsing(self):
        message_ids = list(range(1, 1002))
        canvas = MagicMock()
        with patch.object(
            tasks,
            "_get_job",
            return_value=("running", "score", 12, "unused", "claude"),
        ):
            with patch.object(tasks, "_parse_upload") as parse_upload:
                with patch.object(tasks, "_pending_message_ids", return_value=message_ids):
                    with patch.object(tasks.score_batch, "s", side_effect=lambda *args: args) as sig:
                        with patch.object(tasks, "group", return_value="score-group"):
                            with patch.object(tasks, "chord", return_value=canvas) as make_chord:
                                result = tasks.parse_job.run(41)

        parse_upload.assert_not_called()
        self.assertEqual(result, {"job_id": 41, "status": "scoring", "batches": 3})
        signatures = sig.call_args_list
        self.assertEqual([len(call.args[2]) for call in signatures], [500, 500, 1])
        make_chord.assert_called_once()
        canvas.apply_async.assert_called_once()

    def test_empty_scoring_stage_dispatches_analysis_without_empty_chord(self):
        with patch.object(
            tasks,
            "_get_job",
            return_value=("running", "score", 12, "unused", "claude"),
        ):
            with patch.object(tasks, "_pending_message_ids", return_value=[]):
                with patch.object(tasks.analyze_job, "apply_async") as dispatch:
                    with patch.object(tasks, "chord") as make_chord:
                        result = tasks.parse_job.run(41)

        dispatch.assert_called_once_with(args=(41, 12), queue="llm")
        make_chord.assert_not_called()
        self.assertEqual(result["status"], "llm")

    def test_parse_stage_imports_then_persists_count_before_dispatch(self):
        with patch.object(
            tasks,
            "_get_job",
            return_value=("running", "parse", 12, "chat-directory", "claude"),
        ):
            with patch.object(tasks, "_set_job_stage") as set_stage:
                with patch.object(tasks, "_parse_upload") as parse_upload:
                    with patch.object(tasks, "_count_user_messages", return_value=9):
                        with patch.object(tasks, "_pending_message_ids", return_value=[]):
                            with patch.object(tasks.analyze_job, "apply_async"):
                                tasks.parse_job.run(41)

        parse_upload.assert_called_once_with(12, "chat-directory", "claude")
        self.assertEqual(
            set_stage.call_args_list,
            [
                call(41, "parse", 1),
                call(41, "score", 15, total_messages=9),
            ],
        )

    def test_score_task_rejects_an_upload_unrelated_to_job(self):
        with patch.object(
            tasks,
            "_get_job",
            return_value=("running", "score", 12, "unused", "claude"),
        ):
            with patch.object(tasks, "score_message_batch") as score:
                with self.assertRaisesRegex(ValueError, "does not belong"):
                    tasks.score_batch.run(41, 999, [1])
        score.assert_not_called()

    def test_job_is_not_marked_done_if_last_bundle_analysis_fails(self):
        with patch.object(
            tasks,
            "_get_job",
            return_value=("running", "llm", 12, "unused", "claude"),
        ):
            with patch.object(tasks, "_assert_scoring_complete"):
                with patch.object(tasks, "_set_job_stage"):
                    with patch.object(tasks, "analyze_pending", side_effect=RuntimeError("bad output")):
                        with patch.object(tasks, "_mark_job_done") as mark_done:
                            with self.assertRaisesRegex(RuntimeError, "bad output"):
                                tasks.analyze_job.run(41, 12)
        mark_done.assert_not_called()

    def test_worker_loss_is_requeued_without_marking_the_job_failed(self):
        task = tasks.JobTask()
        with patch.object(tasks, "_mark_job_failed") as mark_failed:
            task.on_failure(WorkerLostError("worker was terminated"), "id", (41,), {}, None)
        mark_failed.assert_not_called()

    def test_fake_provider_does_not_consume_shared_llm_quota(self):
        with patch.object(
            tasks,
            "_get_job",
            return_value=("running", "llm", 12, "unused", "claude"),
        ):
            with patch.object(tasks, "_assert_scoring_complete"):
                with patch.object(tasks, "_set_job_stage"):
                    with patch.object(
                        tasks,
                        "analyze_pending",
                        side_effect=lambda **kwargs: kwargs["before_llm_request"]("fake"),
                    ):
                        with patch.object(tasks, "acquire_llm_slot") as acquire:
                            with patch.object(tasks, "_mark_job_done"):
                                tasks.analyze_job.run(41, 12)
        acquire.assert_not_called()

    def test_rate_limiter_shares_a_model_key_and_returns_retry_delay(self):
        client = MagicMock()
        client.eval.return_value = 0
        acquire_llm_slot("gemma", client=client, limit=2)
        script, key_count, key, period, limit = client.eval.call_args.args
        self.assertIn("redis.call('INCR'", script)
        self.assertEqual((key_count, key, period, limit), (1, "mindtrace:llm-rate:gemma", 60, 2))

        client.eval.return_value = 17
        with self.assertRaises(SharedLLMRateLimitExceeded) as raised:
            acquire_llm_slot("gemma", client=client, limit=2)
        self.assertEqual(raised.exception.retry_after, 17)

    def test_rate_limiter_rejects_nonpositive_limits(self):
        for limit in (0, -1, True):
            with self.subTest(limit=limit):
                with self.assertRaises(ValueError):
                    acquire_llm_slot("gemma", client=MagicMock(), limit=limit)

    def test_enqueue_claims_only_queued_jobs(self):
        class Result:
            def __init__(self, row):
                self.row = row

            def fetchone(self):
                return self.row

        class Connection:
            def __init__(self, status_row):
                self.status_row = status_row
                self.queries = []

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_value, traceback):
                return False

            def execute(self, sql, params):
                self.queries.append((sql, params))
                if "UPDATE jobs" in sql:
                    return Result((41,) if self.status_row == ("queued",) else None)
                return Result(self.status_row)

        queued = Connection(("queued",))
        dispatched = MagicMock(id="celery-id")
        with patch.object(tasks, "get_connection", return_value=queued):
            with patch.object(tasks.parse_job, "apply_async", return_value=dispatched) as apply:
                result = tasks.enqueue_job(41)
        self.assertEqual(result, "celery-id")
        apply.assert_called_once()
        self.assertEqual(apply.call_args.kwargs["queue"], "parse")
        self.assertIn("WHERE id = %s AND status = 'queued'", queued.queries[0][0])

        already_running = Connection(("running",))
        with patch.object(tasks, "get_connection", return_value=already_running):
            with patch.object(tasks.parse_job, "apply_async") as apply:
                self.assertIsNone(tasks.enqueue_job(41))
        apply.assert_not_called()

    def test_score_progress_is_derived_from_persisted_rows(self):
        class Result:
            def __init__(self, value):
                self.value = value

            def fetchone(self):
                return (self.value,)

        class Connection:
            def __init__(self):
                self.query_count = 0
                self.update = None

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_value, traceback):
                return False

            def execute(self, sql, params):
                self.query_count += 1
                if self.query_count == 1:
                    return Result(100)
                if self.query_count == 2:
                    return Result(20)
                self.update = (sql, params)
                return Result(None)

        connection = Connection()
        with patch.object(tasks, "get_connection", return_value=connection):
            tasks._update_score_progress(41, 12)
        sql, params = connection.update
        self.assertIn("GREATEST(progress, %s)", sql)
        self.assertEqual(params, (20, 28, 41))

    def test_llm_progress_advances_per_completed_bundle(self):
        class Connection:
            def __init__(self):
                self.update = None

            def __enter__(self):
                return self

            def __exit__(self, exc_type, exc_value, traceback):
                return False

            def execute(self, sql, params):
                self.update = (sql, params)

        connection = Connection()
        with patch.object(tasks, "get_connection", return_value=connection):
            tasks._update_llm_progress(41, 1, 2)
        sql, params = connection.update
        self.assertIn("stage = 'llm'", sql)
        self.assertEqual(params, (92, 41))


if __name__ == "__main__":
    unittest.main()
