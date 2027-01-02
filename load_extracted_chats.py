import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

from db.connection import get_connection

VALID_ROLES = {"user", "assistant", "system"}
VALID_PLATFORMS = {"chatgpt", "claude", "gemini"}


def _normalise_timestamp(value):
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _text_from_message(message: dict) -> str:
    content = message.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict) and isinstance(block.get("text"), str):
                parts.append(block["text"])
            elif isinstance(block, str):
                parts.append(block)
        return "\n".join(parts)

    text = message.get("text")
    if isinstance(text, str):
        return text
    if content is not None:
        return str(content)
    return ""


def load_folder(
    extracted_dir: str | Path = "extracted_chats",
    upload_id: int = 1,
    platform: str = "claude",
) -> tuple[int, int, int]:
    folder = Path(extracted_dir)
    if platform not in VALID_PLATFORMS:
        raise ValueError(f"Unsupported platform: {platform}")
    if not folder.exists():
        raise FileNotFoundError(f"Extracted chat directory not found: {folder}")

    json_files = sorted(
        path
        for path in folder.glob("*.json")
        if path.name not in {"conversations.json", "manifest.json"}
    )
    conversation_count = 0
    message_count = 0
    skipped_files = 0

    with get_connection() as conn:
        with conn.cursor() as cur:
            for path in json_files:
                try:
                    chat = json.loads(path.read_text(encoding="utf-8"))
                except json.JSONDecodeError as exc:
                    print(f"Skipping invalid JSON {path}: {exc}")
                    skipped_files += 1
                    continue

                if not isinstance(chat, dict) or not isinstance(chat.get("messages"), list):
                    print(f"Skipping invalid chat structure {path}")
                    skipped_files += 1
                    continue

                conversation_uuid = chat.get("uuid")
                if not isinstance(conversation_uuid, str) or not conversation_uuid.strip():
                    conversation_uuid = f"mindtrace-file-{path.stem}"

                title = chat.get("title")
                if title is not None and not isinstance(title, str):
                    title = str(title)
                started_at = None
                for message in chat["messages"]:
                    if not isinstance(message, dict):
                        continue
                    started_at = _normalise_timestamp(
                        message.get("sent_at") or message.get("created_at")
                    )
                    if started_at is not None:
                        break
                if started_at is None:
                    started_at = _normalise_timestamp(chat.get("created_at"))

                cur.execute(
                    """
                    INSERT INTO conversations (
                        upload_id, platform, title, external_id, started_at
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (upload_id, external_id) DO UPDATE
                        SET platform = EXCLUDED.platform,
                            title = EXCLUDED.title,
                            started_at = EXCLUDED.started_at
                    RETURNING id
                    """,
                    (upload_id, platform, title, conversation_uuid, started_at),
                )
                conversation_id = cur.fetchone()[0]
                conversation_count += 1

                for idx, message in enumerate(chat["messages"]):
                    if not isinstance(message, dict):
                        continue

                    role = message.get("role")
                    if not isinstance(role, str):
                        continue
                    role = role.lower()
                    if role == "human":
                        role = "user"
                    if role not in VALID_ROLES:
                        continue

                    text = _text_from_message(message)
                    if not text.strip():
                        continue

                    message_uuid = message.get("uuid")
                    if not isinstance(message_uuid, str) or not message_uuid.strip():
                        message_uuid = f"mindtrace-import-{idx}"

                    sent_at = _normalise_timestamp(
                        message.get("sent_at") or message.get("created_at")
                    )

                    cur.execute(
                        """
                        INSERT INTO messages (
                            conversation_id, role, text, sent_at, external_id
                        )
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (conversation_id, external_id) DO UPDATE
                            SET role = EXCLUDED.role,
                                text = EXCLUDED.text,
                                sent_at = EXCLUDED.sent_at
                        """,
                        (conversation_id, role, text, sent_at, message_uuid),
                    )
                    message_count += 1

    return conversation_count, message_count, skipped_files


def main() -> None:
    parser = argparse.ArgumentParser(description="Load extracted chat JSON files into PostgreSQL")
    parser.add_argument("extracted_dir", nargs="?", default="extracted_chats")
    parser.add_argument("--upload-id", type=int, default=1)
    parser.add_argument("--platform", choices=sorted(VALID_PLATFORMS), default="claude")
    args = parser.parse_args()

    conversations, messages, skipped = load_folder(
        args.extracted_dir,
        upload_id=args.upload_id,
        platform=args.platform,
    )
    print(
        f"Loaded {conversations} conversations and {messages} messages "
        f"({skipped} files skipped)."
    )


if __name__ == "__main__":
    main()
