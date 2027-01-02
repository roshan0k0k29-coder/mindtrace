import io
import json
import tempfile
import tarfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

from analysis.claude_chat_extract import extract_claude_chats
from analysis.extraction_class import ChatExtractor
import load_extracted_chats


class ExtractionTests(unittest.TestCase):
    def test_extracts_uuid_named_files_and_normalizes_roles(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            archive = temp / "export.zip"
            export = [
                {
                    "uuid": "chat-123",
                    "name": "Test chat",
                    "created_at": "2026-01-01T12:00:00Z",
                    "chat_messages": [
                        {
                            "uuid": "message-1",
                            "sender": "human",
                            "text": "Hello",
                            "created_at": "2026-01-01T12:01:00Z",
                        },
                        {
                            "uuid": "message-2",
                            "sender": "assistant",
                            "content": [
                                {"type": "text", "text": "Hello"},
                                {"type": "text", "text": "back"},
                            ],
                        },
                    ],
                }
            ]

            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("conversations.json", json.dumps(export))

            out_dir = temp / "extracted"
            saved = ChatExtractor().claude_extract(archive, out_dir)

            self.assertEqual([path.name for path in saved], ["chat-123.json"])
            chat = json.loads(saved[0].read_text(encoding="utf-8"))
            self.assertEqual(chat["messages"][0]["role"], "user")
            self.assertEqual(chat["messages"][1]["content"], "Hello\nback")
            self.assertEqual(chat["messages"][0]["sent_at"], "2026-01-01T12:01:00Z")

    def test_chatgpt_zip_export_normalizes_mapping_messages_in_timestamp_order(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            archive = temp / "chatgpt.zip"
            export = [
                {
                    "conversation_id": "chatgpt-123",
                    "title": "Mapping export",
                    "create_time": 1767268800,
                    "mapping": {
                        "assistant-node": {
                            "message": {
                                "id": "assistant-message",
                                "author": {"role": "assistant"},
                                "create_time": 1767268860,
                                "content": {"content_type": "text", "parts": ["Reply"]},
                            }
                        },
                        "user-node": {
                            "message": {
                                "id": "user-message",
                                "author": {"role": "user"},
                                "create_time": 1767268800,
                                "content": {"content_type": "text", "parts": ["Question"]},
                            }
                        },
                    },
                }
            ]
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("account/export/conversations.json", json.dumps(export))

            saved = ChatExtractor("chatgpt").extract(archive, temp / "extracted")
            chat = json.loads(saved[0].read_text(encoding="utf-8"))

            self.assertEqual(saved[0].name, "chatgpt-123.json")
            self.assertEqual([message["role"] for message in chat["messages"]], ["user", "assistant"])
            self.assertEqual([message["content"] for message in chat["messages"]], ["Question", "Reply"])
            self.assertEqual(chat["messages"][0]["uuid"], "user-message")
            self.assertEqual(chat["created_at"], "2026-01-01T12:00:00Z")

    def test_chatgpt_mapping_follows_current_branch_and_keeps_message_model(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            archive = temp / "chatgpt.zip"
            export = [
                {
                    "conversation_id": "branched-chat",
                    "current_node": "active-answer",
                    "mapping": {
                        "question": {
                            "parent": None,
                            "message": {
                                "author": {"role": "user"},
                                "content": {"parts": ["Question"]},
                            },
                        },
                        "old-answer": {
                            "parent": "question",
                            "message": {
                                "author": {"role": "assistant"},
                                "content": {"parts": ["Old answer"]},
                            },
                        },
                        "active-answer": {
                            "parent": "question",
                            "message": {
                                "author": {"role": "assistant"},
                                "content": {"parts": ["Active answer"]},
                                "metadata": {"model_slug": "gpt-test"},
                            },
                        },
                    },
                }
            ]
            with zipfile.ZipFile(archive, "w") as zf:
                zf.writestr("conversations.json", json.dumps(export))

            saved = ChatExtractor("chatgpt").extract(archive, temp / "extracted")
            chat = json.loads(saved[0].read_text(encoding="utf-8"))

            self.assertEqual(
                [message["content"] for message in chat["messages"]],
                ["Question", "Active answer"],
            )
            self.assertEqual(chat["messages"][1]["model"], "gpt-test")

    def test_gemini_takeout_json_file_extracts_prompt_and_available_response(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            source = temp / "My Activity.json"
            source.write_text(
                json.dumps(
                    [
                        {
                            "title": "Asked Gemini: Summarize this",
                            "time": "2026-03-01T09:30:00Z",
                            "details": [
                                {"name": "Prompt", "value": "Summarize this"},
                                {"name": "Response", "value": "A concise summary."},
                            ],
                        }
                    ]
                ),
                encoding="utf-8",
            )

            saved = ChatExtractor("gemini").extract(source, temp / "extracted")
            chat = json.loads(saved[0].read_text(encoding="utf-8"))

            self.assertEqual(len(saved), 1)
            self.assertEqual(chat["title"], "Asked Gemini: Summarize this")
            self.assertEqual([message["role"] for message in chat["messages"]], ["user", "assistant"])
            self.assertEqual(
                [message["content"] for message in chat["messages"]],
                ["Summarize this", "A concise summary."],
            )
            self.assertEqual(chat["messages"][0]["sent_at"], "2026-03-01T09:30:00Z")

    def test_gemini_takeout_archives_extract_prompt_response_and_local_time(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            temp = Path(temp_dir)
            activity_html = b"""
                <div class="outer-cell mdl-cell mdl-cell--12-col">
                  <div class="mdl-grid">
                    <div class="mdl-cell mdl-typography--body-1">Prompted Explain this</div>
                    <div class="mdl-cell mdl-typography--caption">13 Feb 2026, 10:20:42 WET</div>
                    <div class="mdl-cell mdl-typography--body-1">A short <b>explanation</b>.</div>
                    <div class="mdl-cell mdl-typography--body-1">Products: Gemini Apps</div>
                  </div>
                </div>
            """
            tgz_path = temp / "takeout.tgz"
            with tarfile.open(tgz_path, "w:gz") as archive:
                member = tarfile.TarInfo(
                    "Takeout/My Activity/Gemini Apps/My Activity.html"
                )
                member.size = len(activity_html)
                archive.addfile(member, io.BytesIO(activity_html))
            zip_path = temp / "takeout.zip"
            with zipfile.ZipFile(zip_path, "w") as archive:
                archive.writestr(
                    "Takeout/My Activity/Gemini Apps/My Activity.html",
                    activity_html,
                )

            for archive_path in (tgz_path, zip_path):
                with self.subTest(archive=archive_path.suffix):
                    saved = ChatExtractor("gemini").extract(
                        archive_path,
                        temp / f"extracted-{archive_path.suffix[1:]}",
                    )
                    chat = json.loads(saved[0].read_text(encoding="utf-8"))

                    self.assertIsNone(chat["title"])
                    self.assertEqual(len(chat["messages"]), 2)
                    self.assertEqual(chat["messages"][0]["content"], "Explain this")
                    self.assertEqual(chat["messages"][1]["content"], "A short explanation.")
                    self.assertEqual(
                        chat["messages"][0]["sent_at"],
                        "2026-02-13T10:20:42Z",
                    )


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
    def __init__(self, cursor):
        self._cursor = cursor

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return False

    def cursor(self):
        return self._cursor


class LoaderTests(unittest.TestCase):
    def test_loader_normalizes_utc_and_skips_empty_messages(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            (folder / "chat.json").write_text(
                json.dumps(
                    {
                        "title": "UTC test",
                        "messages": [
                            {
                                "role": "user",
                                "content": "   ",
                                "sent_at": "2026-01-01T12:00:00",
                            },
                            {
                                "role": "assistant",
                                "content": "Hello",
                                "sent_at": "2026-01-01T12:01:00+02:00",
                            },
                        ],
                    }
                ),
                encoding="utf-8",
            )

            cursor = FakeCursor()
            connection = FakeConnection(cursor)
            with patch.object(load_extracted_chats, "get_connection", return_value=connection):
                counts = load_extracted_chats.load_folder(folder, upload_id=7)

            self.assertEqual(counts, (1, 1, 0))
            conversation_insert = cursor.executions[0][1]
            message_insert = cursor.executions[-1][1]
            self.assertEqual(conversation_insert[3], "mindtrace-file-chat")
            self.assertEqual(conversation_insert[4].tzinfo, load_extracted_chats.timezone.utc)
            self.assertEqual(message_insert[2], "Hello")
            self.assertEqual(message_insert[4], "mindtrace-import-1")
            self.assertEqual(message_insert[3].tzinfo, load_extracted_chats.timezone.utc)

    def test_loader_skips_bad_json_and_upserts_messages(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            folder = Path(temp_dir)
            (folder / "bad.json").write_text("{bad", encoding="utf-8")
            (folder / "chat.json").write_text(
                json.dumps(
                    {
                        "uuid": "chat-123",
                        "title": "Test",
                        "created_at": "2026-01-01T12:00:00Z",
                        "messages": [
                            {
                                "uuid": "message-1",
                                "role": "human",
                                "content": "Hello",
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            cursor = FakeCursor()
            connection = FakeConnection(cursor)
            with patch.object(load_extracted_chats, "get_connection", return_value=connection):
                counts = load_extracted_chats.load_folder(folder, upload_id=7)

            self.assertEqual(counts, (1, 1, 1))
            message_insert = cursor.executions[-1]
            self.assertIn("ON CONFLICT (conversation_id, external_id)", message_insert[0])
            self.assertEqual(message_insert[1][1], "user")
            self.assertEqual(message_insert[1][2], "Hello")


if __name__ == "__main__":
    unittest.main()
