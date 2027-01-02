import unittest
from unittest.mock import patch

from worker import sentiment


class TinyTokenizer:
    model_max_length = 4

    def num_special_tokens_to_add(self, pair=False):
        return 0

    def encode(self, text, add_special_tokens=False, truncation=False):
        return list(text)

    def decode(self, token_ids, skip_special_tokens=True, clean_up_tokenization_spaces=False):
        return "".join(token_ids)


class StubPipeline:
    tokenizer = TinyTokenizer()

    def __init__(self, output_factory=None):
        self.calls = []
        self.output_factory = output_factory

    def __call__(self, texts, **kwargs):
        self.calls.append((list(texts), kwargs))
        if self.output_factory:
            return self.output_factory(texts)
        return [{"label": "neutral", "score": 0.5} for _ in texts]


class SentimentEdgeCaseTests(unittest.TestCase):
    def test_empty_text_collection_does_not_load_the_model(self):
        with patch.object(sentiment, "_get_model") as get_model:
            self.assertEqual(sentiment.score_messages([]), [])
        get_model.assert_not_called()

    def test_none_is_neutral_but_other_non_string_values_are_rejected(self):
        result = sentiment.score_messages([None])
        self.assertEqual(result[0]["label"], "neutral")
        self.assertEqual(result[0]["score"], 0.0)
        for invalid in (123, {"text": "value"}, ["text"]):
            with self.subTest(invalid=invalid):
                with self.assertRaises(TypeError):
                    sentiment.score_messages([invalid])

    def test_pipeline_results_must_match_each_submitted_batch(self):
        pipeline = StubPipeline(output_factory=lambda texts: [])
        with patch.object(sentiment, "_model", pipeline):
            with self.assertRaisesRegex(RuntimeError, "unexpected number"):
                sentiment.score_messages(["hello"])

    def test_long_message_chunks_are_all_scored_and_aggregated(self):
        pipeline = StubPipeline()
        with patch.object(sentiment, "_model", pipeline):
            results = sentiment.score_messages(["abcdefghij"], batch_size=2)

        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["label"], "neutral")
        self.assertEqual(results[0]["score"], 0.5)
        self.assertEqual(sum(len(call[0]) for call in pipeline.calls), 3)

    def test_model_without_tokenizer_fails_loudly_for_nonempty_text(self):
        class MissingTokenizer:
            def __call__(self, texts, **kwargs):
                return [{"label": "neutral", "score": 1.0} for _ in texts]

        with patch.object(sentiment, "_model", MissingTokenizer()):
            with self.assertRaisesRegex(RuntimeError, "missing its tokenizer"):
                sentiment.score_messages(["text"])


if __name__ == "__main__":
    unittest.main()
