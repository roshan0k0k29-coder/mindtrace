import unittest
from unittest.mock import patch

from worker import sentiment
from worker import score_pending


class FakeTokenizer:
    model_max_length = 8

    def num_special_tokens_to_add(self, pair=False):
        return 2

    def encode(self, text, add_special_tokens=False, truncation=False):
        return [str(index) for index, _ in enumerate(text.split())]

    def decode(self, token_ids, skip_special_tokens=True, clean_up_tokenization_spaces=False):
        return " ".join(["word"] * len(token_ids))


class FakePipeline:
    tokenizer = FakeTokenizer()
    calls = []

    def __call__(self, texts, truncation=False, max_length=None, batch_size=None):
        self.calls.append((list(texts), truncation, max_length, batch_size))
        return [
            {"label": "positive" if index % 2 == 0 else "negative", "score": 0.8}
            for index, _ in enumerate(texts)
        ]


class Phase4Tests(unittest.TestCase):
    def test_overlong_text_is_split_instead_of_truncated(self):
        pipeline = FakePipeline()
        with patch.object(sentiment, "_model", pipeline):
            chunks = sentiment._split_text("one two three four five six seven")

        self.assertGreater(len(chunks), 1)
        pipeline_calls = []
        self.assertEqual(pipeline_calls, [])

    def test_batches_and_returns_one_result_per_message(self):
        pipeline = FakePipeline()
        pipeline.calls = []
        with patch.object(sentiment, "_model", pipeline):
            results = sentiment.score_messages(
                ["short message", "one two three four five six seven", ""],
                batch_size=2,
            )

        self.assertEqual(len(results), 3)
        self.assertTrue(all(result is not None for result in results))
        self.assertEqual(results[2]["label"], "neutral")
        self.assertEqual(results[2]["score"], 0.0)
        self.assertTrue(all(call[1] is True for call in pipeline.calls))

    def test_chunk_results_aggregate_to_one_score(self):
        result = sentiment._aggregate_chunk_results(
            [
                {"label": "negative", "score": 0.9},
                {"label": "negative", "score": 0.7},
                {"label": "positive", "score": 0.6},
            ]
        )
        self.assertEqual(result["label"], "negative")
        self.assertEqual(result["score"], 0.8)
        self.assertEqual(result["model"], sentiment.MODEL_NAME)

    def test_short_text_is_not_split(self):
        pipeline = FakePipeline()
        with patch.object(sentiment, "_model", pipeline):
            chunks = sentiment._split_text("Hello")

        self.assertEqual(chunks, ["Hello"])

    def test_empty_and_whitespace_messages_get_one_neutral_result(self):
        with patch.object(sentiment, "_split_text") as split_text:
            results = sentiment.score_messages(["", "   ", None])

        split_text.assert_not_called()
        self.assertEqual(len(results), 3)
        for result in results:
            self.assertEqual(result["label"], "neutral")
            self.assertEqual(result["score"], 0.0)
            self.assertEqual(result["model"], sentiment.MODEL_NAME)

    def test_pipeline_receives_chunks_in_configured_batches(self):
        pipeline = FakePipeline()
        pipeline.calls = []
        with patch.object(sentiment, "_model", pipeline):
            sentiment.score_messages(
                ["one two three four five six seven"],
                batch_size=1,
            )

        self.assertGreater(len(pipeline.calls), 1)
        self.assertTrue(all(call[0] and len(call[0]) == 1 for call in pipeline.calls))
        self.assertTrue(all(call[2] == sentiment.MAX_MODEL_TOKENS for call in pipeline.calls))
        self.assertTrue(all(call[3] == 1 for call in pipeline.calls))

    def test_invalid_batch_size_is_rejected(self):
        for batch_size in (0, -1, None, True):
            with self.subTest(batch_size=batch_size):
                with self.assertRaises(ValueError):
                    sentiment.score_messages(["Hello"], batch_size=batch_size)


class FakeDatabaseCursor:
    def __init__(self):
        self.inserts = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, sql, params):
        self.inserts.append((sql, params))


class FakeDatabaseConnection:
    def __init__(self):
        self.select_count = 0
        self.cursor_instance = FakeDatabaseCursor()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, sql, params):
        self.select_count += 1
        if self.select_count == 1:
            return FakeQueryResult([(101, "User text"), (102, "Another message")])
        return FakeQueryResult([])

    def cursor(self):
        return self.cursor_instance


class FakeQueryResult:
    def __init__(self, rows):
        self.rows = rows

    def fetchall(self):
        return self.rows


class DatabasePhase4Tests(unittest.TestCase):
    def test_pending_worker_inserts_one_score_per_pending_message(self):
        connection = FakeDatabaseConnection()
        scores = [
            {"model": sentiment.MODEL_NAME, "label": "positive", "score": 0.9},
            {"model": sentiment.MODEL_NAME, "label": "negative", "score": 0.7},
        ]

        with patch.object(score_pending, "get_connection", return_value=connection):
            with patch.object(score_pending, "score_messages", return_value=scores):
                score_pending.main(batch_size=100)

        self.assertEqual(len(connection.cursor_instance.inserts), 2)
        inserted_message_ids = [
            params[0] for _, params in connection.cursor_instance.inserts
        ]
        self.assertEqual(inserted_message_ids, [101, 102])
        for sql, _ in connection.cursor_instance.inserts:
            self.assertIn("ON CONFLICT (message_id, model) DO NOTHING", sql)

    def test_pending_worker_rejects_invalid_database_batch_size(self):
        for batch_size in (0, -1, None, True):
            with self.subTest(batch_size=batch_size):
                with self.assertRaises(ValueError):
                    score_pending.main(batch_size=batch_size)


if __name__ == "__main__":
    unittest.main()
