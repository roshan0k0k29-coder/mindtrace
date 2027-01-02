import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from analysis.claude_chat_extract import extract_claude_chats
from analysis.extraction_class import ChatExtractor


def write_export(path, content, member_name="conversations.json"):
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr(member_name, content)


class ExtractorEdgeCaseTests(unittest.TestCase):
    def test_finds_nested_export_file_and_sanitizes_unsafe_uuid(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            archive = temp / "export.zip"
            write_export(
                archive,
                json.dumps(
                    [
                        {
                            "uuid": "../bad/name",
                            "name": "Safe output",
                            "chat_messages": [
                                {"sender": "HUMAN", "text": "Hello"},
                                {"sender": "assistant", "content": [{"text": "Reply"}]},
                                {"sender": "tool", "text": "not imported"},
                            ],
                        }
                    ]
                ),
                "account/export/conversations.json",
            )

            saved = extract_claude_chats(archive, temp / "out")

            self.assertEqual(len(saved), 1)
            self.assertEqual(saved[0].parent, temp / "out")
            self.assertRegex(saved[0].stem, r"^uuid-[a-f0-9]{24}$")
            chat = json.loads(saved[0].read_text(encoding="utf-8"))
            self.assertEqual([message["role"] for message in chat["messages"]], ["user", "assistant"])
            self.assertEqual(chat["messages"][1]["content"], "Reply")

    def test_fallback_conversation_id_is_stable_and_messages_keep_empty_text(self):
        export = [
            {
                "name": "No external ID",
                "created_at": "2026-02-03T10:00:00Z",
                "chat_messages": [
                    {"sender": "user", "content": ""},
                    None,
                    {"sender": "assistant", "content": [{"text": "A"}, {"text": "B"}]},
                ],
            }
        ]
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            archive = temp / "export.zip"
            write_export(archive, json.dumps(export))

            first = extract_claude_chats(archive, temp / "first")
            second = extract_claude_chats(archive, temp / "second")

            self.assertEqual(first[0].name, second[0].name)
            messages = json.loads(first[0].read_text(encoding="utf-8"))["messages"]
            self.assertEqual(messages[0]["content"], "")
            self.assertEqual(messages[1]["content"], "A\nB")
            self.assertEqual(messages[1]["sent_at"], None)

    def test_invalid_zip_member_json_shape_and_missing_member_raise(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            archive = temp / "export.zip"

            write_export(archive, "not-json")
            with self.assertRaises(json.JSONDecodeError):
                extract_claude_chats(archive, temp / "invalid-json")

            write_export(archive, json.dumps({"chat": []}))
            with self.assertRaisesRegex(ValueError, "must contain a JSON list"):
                extract_claude_chats(archive, temp / "invalid-shape")

            write_export(archive, "[]", "manifest.json")
            with self.assertRaisesRegex(ValueError, "does not contain conversations.json"):
                extract_claude_chats(archive, temp / "missing-member")

    def test_non_object_entries_are_skipped(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            archive = temp / "export.zip"
            write_export(archive, json.dumps([None, "bad", {"uuid": "ok", "chat_messages": []}]))

            saved = extract_claude_chats(archive, temp / "out")

            self.assertEqual([path.name for path in saved], ["ok.json"])
            self.assertEqual(json.loads(saved[0].read_text(encoding="utf-8"))["messages"], [])

    def test_extractor_rejects_unknown_backend_explicitly(self):
        with self.assertRaises(ValueError):
            ChatExtractor("gemini").claude_extract("unused.zip")


if __name__ == "__main__":
    unittest.main()
