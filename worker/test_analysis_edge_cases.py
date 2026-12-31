import json
import unittest
from contextlib import contextmanager
from datetime import date, datetime, timezone
from unittest.mock import patch

from worker import analyze


class QueryResult:
    def __init__(self, row=None, rows=None):
        self.row = row
        self.rows = rows or []

    def fetchone(self):
        return self.row

    def fetchall(self):
        return self.rows


class FakeAnalysisConnection:
    def __init__(self, cache_hit=False, prompt_exists=False):
        self.executions = []
        self.commit_count = 0
        self.transaction_count = 0
        self.cache_hit = cache_hit
        self.prompt_exists = prompt_exists
        self.next_insight_id = 501
        self.rows = [
            (7, date(2026, 1, 5), 12, 101, "user", "I felt low.", datetime(2026, 1, 5, tzinfo=timezone.utc)),
            (7, date(2026, 1, 5), 12, 102, "assistant", "Tell me more.", datetime(2026, 1, 6, tzinfo=timezone.utc)),
            (7, date(2026, 1, 12), 12, 103, "user", "A new week.", datetime(2026, 1, 12, tzinfo=timezone.utc)),
            (8, date(2026, 1, 5), 13, 201, "user", "A different chat.", datetime(2026, 1, 5, tzinfo=timezone.utc)),
        ]

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def commit(self):
        self.commit_count += 1

    @contextmanager
    def transaction(self):
        self.transaction_count += 1
        yield

    def execute(self, sql, params=None):
        normalized = " ".join(sql.split())
        self.executions.append((normalized, params))
        if "SELECT id, template FROM prompt_versions" in normalized:
            return QueryResult((3, analyze.PROMPT_TEMPLATE) if self.prompt_exists else None)
        if "INSERT INTO prompt_versions" in normalized:
            return QueryResult((3,))
        if "SELECT c.id," in normalized:
            return QueryResult(rows=self.rows)
        if "FROM analysis_bundles" in normalized:
            return QueryResult((params[0],) if self.cache_hit else None)
        if "INSERT INTO insights" in normalized:
            result = QueryResult((self.next_insight_id,))
            self.next_insight_id += 1
            return result
        return QueryResult()


class AnalysisPipelineEdgeCaseTests(unittest.TestCase):
    def test_fetch_groups_messages_by_chat_and_monday_week(self):
        connection = FakeAnalysisConnection()
        grouped = analyze._fetch_weekly_bundles(connection)

        self.assertEqual(set(grouped), {(7, date(2026, 1, 5)), (7, date(2026, 1, 12)), (8, date(2026, 1, 5))})
        self.assertEqual(
            [item["message_id"] for item in grouped[(7, date(2026, 1, 5))]["messages"]],
            [101, 102],
        )
        self.assertEqual(grouped[(7, date(2026, 1, 5))]["patient_id"], 12)
        self.assertTrue(all("sent_at" in message for bundle in grouped.values() for message in bundle["messages"]))

    def test_pipeline_saves_bundle_and_replaces_insights_with_exact_evidence(self):
        connection = FakeAnalysisConnection()
        progress_updates = []
        with patch.object(analyze, "get_connection", return_value=connection):
            with patch.object(analyze, "get_llm", return_value=analyze.FakeLLM()):
                processed, skipped = analyze.analyze_pending(
                    on_bundle_complete=lambda completed, total: progress_updates.append(
                        (completed, total)
                    )
                )

        self.assertEqual((processed, skipped), (3, 0))
        self.assertEqual(progress_updates, [(1, 3), (2, 3), (3, 3)])
        self.assertEqual(connection.transaction_count, 3)
        bundle_sql = next(sql for sql, _ in connection.executions if "INSERT INTO analysis_bundles" in sql)
        self.assertIn("ON CONFLICT (conversation_id, period_start) DO UPDATE", bundle_sql)
        serialized_bundle = next(
            params[3]
            for sql, params in connection.executions
            if "INSERT INTO analysis_bundles" in sql
        )
        self.assertEqual(len(json.loads(serialized_bundle)), 2)
        insight_rows = [
            params for sql, params in connection.executions if "INSERT INTO insights" in sql
        ]
        evidence_rows = [
            params for sql, params in connection.executions if "INSERT INTO evidence" in sql
        ]
        self.assertEqual(len(insight_rows), 3)
        self.assertEqual(len(evidence_rows), 3)
        self.assertTrue(
            any(sql.startswith("DELETE FROM insights") for sql, _ in connection.executions)
        )
        for params in evidence_rows:
            source = next(
                message["text"]
                for bundle in analyze._fetch_weekly_bundles(connection).values()
                for message in bundle["messages"]
                if message["message_id"] == params[1]
            )
            self.assertEqual(source[params[2]:params[3]], params[4])

    def test_cached_bundles_skip_model_and_writes(self):
        connection = FakeAnalysisConnection(cache_hit=True, prompt_exists=True)
        with patch.object(analyze, "get_connection", return_value=connection):
            with patch.object(analyze, "get_llm", return_value=analyze.FakeLLM()):
                processed, skipped = analyze.analyze_pending()

        self.assertEqual((processed, skipped), (0, 3))
        self.assertEqual(connection.transaction_count, 0)
        self.assertFalse(any("INSERT INTO evidence" in sql for sql, _ in connection.executions))

    def test_prompt_version_mismatch_fails_before_analysis_writes(self):
        connection = FakeAnalysisConnection(prompt_exists=True)

        class ChangedPromptConnection(FakeAnalysisConnection):
            def execute(self, sql, params=None):
                if "SELECT id, template FROM prompt_versions" in " ".join(sql.split()):
                    return QueryResult((3, "outdated prompt"))
                return super().execute(sql, params)

        connection = ChangedPromptConnection()
        with patch.object(analyze, "get_connection", return_value=connection):
            with patch.object(analyze, "get_llm", return_value=analyze.FakeLLM()):
                with self.assertRaisesRegex(RuntimeError, "increment PROMPT_VERSION"):
                    analyze.analyze_pending()

        self.assertFalse(any("INSERT INTO analysis_bundles" in sql for sql, _ in connection.executions))


if __name__ == "__main__":
    unittest.main()
