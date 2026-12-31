import json
import os
import unittest
from unittest.mock import MagicMock, patch

from worker import analyze
from worker.analyze import (
    FakeLLM,
    input_hash,
    validate_insights,
)


class AnalysisValidationTests(unittest.TestCase):
    def setUp(self):
        self.messages = [
            {"message_id": 17, "role": "user", "text": "I felt anxious after work."},
            {"message_id": 18, "role": "assistant", "text": "What helped you cope?"},
        ]

    def test_valid_quote_resolves_to_exact_source_span(self):
        result = validate_insights(
            json.dumps(
                {
                    "insights": [
                        {
                            "category": "mood",
                            "summary": "The user described anxiety.",
                            "evidence": [
                                {"message_id": 17, "quote": "felt anxious"}
                            ],
                        }
                    ]
                }
            ),
            self.messages,
        )

        citation = result[0]["evidence"][0]
        source = self.messages[0]["text"]
        self.assertEqual(source[citation["char_start"]:citation["char_end"]], citation["quote"])

    def test_unicode_quote_offsets_slice_the_original_text(self):
        messages = [
            {"message_id": 31, "role": "user", "text": "🙂 I felt calmer."}
        ]
        result = validate_insights(
            {
                "insights": [
                    {
                        "category": "mood",
                        "summary": "The user felt calmer.",
                        "evidence": [{"message_id": 31, "quote": "felt calmer"}],
                    }
                ]
            },
            messages,
        )
        citation = result[0]["evidence"][0]
        self.assertEqual(
            messages[0]["text"][citation["char_start"]:citation["char_end"]],
            citation["quote"],
        )

    def test_unknown_message_and_nonmatching_quote_are_rejected(self):
        invalid_citations = [
            {"message_id": 99, "quote": "not in the chat"},
            {"message_id": 17, "quote": "anxious after lunch"},
        ]
        for citation in invalid_citations:
            with self.subTest(citation=citation):
                with self.assertRaises(ValueError):
                    validate_insights(
                        {
                            "insights": [
                                {
                                    "category": "mood",
                                    "summary": "Observation",
                                    "evidence": [citation],
                                }
                            ]
                        },
                        self.messages,
                    )

    def test_unknown_category_is_rejected(self):
        with self.assertRaises(ValueError):
            validate_insights(
                {
                    "insights": [
                        {
                            "category": "major_depressive_disorder",
                            "summary": "Diagnosis",
                            "evidence": [{"message_id": 17, "quote": "anxious"}],
                        }
                    ]
                },
                self.messages,
            )

    def test_malformed_response_shapes_and_citations_are_rejected(self):
        invalid_responses = [
            "not-json",
            [],
            {},
            {"insights": None},
            {"insights": [None]},
            {
                "insights": [
                    {
                        "category": "mood",
                        "summary": " ",
                        "evidence": [{"message_id": 17, "quote": "anxious"}],
                    }
                ]
            },
            {
                "insights": [
                    {
                        "category": "mood",
                        "summary": "Observation",
                        "evidence": [],
                    }
                ]
            },
            {
                "insights": [
                    {
                        "category": "mood",
                        "summary": "Observation",
                        "evidence": [{"message_id": True, "quote": "anxious"}],
                    }
                ]
            },
            {
                "insights": [
                    {
                        "category": "mood",
                        "summary": "Observation",
                        "evidence": [{"message_id": 17, "quote": ""}],
                    }
                ]
            },
        ]
        for response in invalid_responses:
            with self.subTest(response=response):
                with self.assertRaises(ValueError):
                    validate_insights(response, self.messages)

    def test_fake_llm_returns_valid_test_json(self):
        output = FakeLLM().generate(self.messages, "unused")
        validated = validate_insights(output, self.messages)
        citation = validated[0]["evidence"][0]
        self.assertEqual(citation["message_id"], 17)
        self.assertEqual(citation["quote"], self.messages[0]["text"])

    def test_fake_llm_handles_empty_week_without_evidence(self):
        self.assertEqual(FakeLLM().generate([], "unused"), '{"insights":[]}')

    def test_input_hash_is_stable_and_tracks_message_changes(self):
        self.assertEqual(input_hash(self.messages), input_hash(self.messages))
        changed = [dict(self.messages[0]), dict(self.messages[1])]
        changed[0]["text"] += " I went for a walk."
        self.assertNotEqual(input_hash(self.messages), input_hash(changed))

    def test_openrouter_adapter_uses_configured_model_and_prompt(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = json.dumps(
            {"choices": [{"message": {"content": '{"insights":[]}'}}]}
        ).encode("utf-8")
        with patch.dict(
            os.environ,
            {
                "MINDTRACE_LLM_PROVIDER": "openrouter",
                "MINDTRACE_LLM_MODEL": "google/gemma-4-26b-a4b4-it:free",
                "OPENROUTER_API_KEY": "test-key",
            },
            clear=True,
        ):
            with patch.object(analyze, "urlopen", return_value=response) as urlopen:
                llm = analyze.get_llm()
                output = llm.generate(self.messages, analyze.PROMPT_TEMPLATE)

        request = urlopen.call_args.args[0]
        body = json.loads(request.data.decode("utf-8"))
        self.assertEqual(llm.model, "google/gemma-4-26b-a4b4-it:free")
        self.assertEqual(body["model"], llm.model)
        self.assertIn("I felt anxious after work.", body["messages"][0]["content"])
        self.assertEqual(output, '{"insights":[]}')

    def test_real_provider_configuration_requires_key_and_known_provider(self):
        with patch.dict(os.environ, {"MINDTRACE_LLM_PROVIDER": "openrouter"}, clear=True):
            with self.assertRaisesRegex(ValueError, "OPENROUTER_API_KEY is required"):
                analyze.get_llm()
        with patch.dict(
            os.environ,
            {"MINDTRACE_LLM_PROVIDER": "unsupported"},
            clear=True,
        ):
            with self.assertRaisesRegex(ValueError, "Unsupported MINDTRACE_LLM_PROVIDER"):
                analyze.get_llm()


if __name__ == "__main__":
    unittest.main()
