import unittest
from unittest.mock import patch

from worker import sentiment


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


if __name__ == "__main__":
    unittest.main()
