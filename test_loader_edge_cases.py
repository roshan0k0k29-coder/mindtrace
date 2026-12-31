import json
import tempfile
import unittest
import zipfile
from datetime import timezone
from pathlib import Path
from unittest.mock import patch

from analysis.claude_chat_extract import extract_claude_chats
import load_extracted_chats as loader


class FakeCursor:
    def __init__(self):
        self.executions = []

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def execute(self, sql, params):
        self.executions.append((sql, params))

    def fetchone(self):
        return (42,)


class FakeConnection:
    def __init__(self):
        self.cursor_instance = FakeCursor()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def cursor(self):
        return self.cursor_instance


class LoaderEdgeCaseTests(unittest.TestCase):
    def test_rejects_missing_directory_and_unsupported_platform_before_connecting(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            missing = Path(temp_dir) / "missing"
            with patch.object(loader, "get_connection") as get_connection:
                with self.assertRaises(FileNotFoundError):
                    loader.load_folder(missing)
                with self.assertRaises(ValueError):
                    loader.load_folder(temp_dir, platform="unknown")
            get_connection.assert_not_called()

    def test_skips_invalid_chat_structures_and_ignores_export_manifests(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            (folder / "bad.json").write_text("{", encoding="utf-8")
            (folder / "scalar.json").write_text(json.dumps([]), encoding="utf-8")
            (folder / "wrong-messages.json").write_text(
                json.dumps({"messages": "not-a-list"}), encoding="utf-8"
            )
            (folder / "conversations.json").write_text("invalid", encoding="utf-8")
            (folder / "manifest.json").write_text("invalid", encoding="utf-8")
            connection = FakeConnection()
            with patch.object(loader, "get_connection", return_value=connection):
                counts = loader.load_folder(folder)

            self.assertEqual(counts, (0, 0, 3))
            self.assertEqual(connection.cursor_instance.executions, [])

    def test_ignores_bad_messages_and_normalizes_timestamp_and_text_fallbacks(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            (folder / "chat.json").write_text(
                json.dumps(
                    {
                        "messages": [
                            None,
                            {"role": 2, "content": "wrong role type"},
                            {"role": "tool", "content": "unsupported role"},
                            {"role": "human", "content": "   "},
                            {
                                "role": "assistant",
                                "text": "Fallback text",
                                "sent_at": "not-a-date",
                            },
                            {
                                "role": "system",
                                "content": [
                                    {"text": "first"},
                                    "ignored",
                                    "second",
                                    {"text": 7},
                                ],
                                "created_at": "2026-04-05T12:00:00+02:00",
                            },
                        ]
                    }
                ),
                encoding="utf-8",
            )
            connection = FakeConnection()
            with patch.object(loader, "get_connection", return_value=connection):
                counts = loader.load_folder(folder)

            inserts = connection.cursor_instance.executions
            self.assertEqual(counts, (1, 2, 0))
            message_inserts = [entry for entry in inserts if "INSERT INTO messages" in entry[0]]
            self.assertEqual([params[1] for _, params in message_inserts], ["assistant", "system"])
            self.assertEqual(message_inserts[0][1][2], "Fallback text")
            self.assertIsNone(message_inserts[0][1][3])
            self.assertEqual(message_inserts[1][1][2], "first\nignored\nsecond")
            self.assertEqual(message_inserts[1][1][3].tzinfo, timezone.utc)
            self.assertEqual(message_inserts[1][1][3].hour, 10)

    def test_timestamp_and_content_helpers_handle_malformed_values(self):
        self.assertIsNone(loader._normalise_timestamp(None))
        self.assertIsNone(loader._normalise_timestamp("  "))
        self.assertIsNone(loader._normalise_timestamp("2026-99-99"))
        self.assertEqual(loader._text_from_message({"content": 5}), "5")
        self.assertEqual(loader._text_from_message({"content": None}), "")

    def test_empty_folder_returns_zero_counts(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            with patch.object(loader, "get_connection", return_value=FakeConnection()):
                self.assertEqual(loader.load_folder(temp_dir), (0, 0, 0))

    def test_extracted_export_flows_into_loader(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            archive = temp / "export.zip"
            with zipfile.ZipFile(archive, "w") as export:
                export.writestr(
                    "conversations.json",
                    json.dumps(
                        [
                            {
                                "uuid": "chat-1",
                                "name": "End to end",
                                "chat_messages": [
                                    {
                                        "uuid": "msg-1",
                                        "sender": "human",
                                        "text": "Exact source quote.",
                                        "created_at": "2026-06-01T12:00:00Z",
                                    }
                                ],
                            }
                        ]
                    ),
                )
            extracted = extract_claude_chats(archive, temp / "extracted")
            connection = FakeConnection()
            with patch.object(loader, "get_connection", return_value=connection):
                counts = loader.load_folder(temp / "extracted", upload_id=9)

            message_inserts = [
                params
                for sql, params in connection.cursor_instance.executions
                if "INSERT INTO messages" in sql
            ]
            self.assertEqual(counts, (1, 1, 0))
            self.assertEqual(len(extracted), 1)
            self.assertEqual(message_inserts[0][1], "user")
            self.assertEqual(message_inserts[0][2], "Exact source quote.")
            self.assertEqual(message_inserts[0][4], "msg-1")

    def test_missing_external_ids_are_stable_across_parse_retries(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            (folder / "stable-chat.json").write_text(
                json.dumps(
                    {
                        "messages": [
                            {"role": "user", "content": "one"},
                            {"role": "assistant", "content": "two"},
                        ]
                    }
                ),
                encoding="utf-8",
            )

            first_connection = FakeConnection()
            with patch.object(loader, "get_connection", return_value=first_connection):
                loader.load_folder(folder, upload_id=9)
            first_params = [params for _, params in first_connection.cursor_instance.executions]

            second_connection = FakeConnection()
            with patch.object(loader, "get_connection", return_value=second_connection):
                loader.load_folder(folder, upload_id=9)
            second_params = [params for _, params in second_connection.cursor_instance.executions]

            self.assertEqual(first_params, second_params)
            self.assertEqual(first_params[0][3], "mindtrace-file-stable-chat")
            self.assertEqual(first_params[1][4], "mindtrace-import-0")
            self.assertEqual(first_params[2][4], "mindtrace-import-1")


if __name__ == "__main__":
    unittest.main()
