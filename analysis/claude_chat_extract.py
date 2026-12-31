import hashlib
import json
import re
import zipfile
from pathlib import Path


def _text_from_message(message: dict) -> str:
    text = message.get("text")
    if isinstance(text, str):
        return text

    content = message.get("content")
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if not isinstance(block, dict):
                continue
            block_text = block.get("text")
            if isinstance(block_text, str):
                parts.append(block_text)
        return "\n".join(parts)
    return ""


def _stable_fallback_uuid(chat: dict, index: int) -> str:
    identity = {
        "title": chat.get("name") or chat.get("title") or f"untitled_{index}",
        "created_at": chat.get("created_at"),
        "index": index,
    }
    digest = hashlib.sha256(
        json.dumps(identity, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return f"claude-fallback-{digest[:24]}"


def _safe_filename_uuid(conversation_uuid: str) -> str:
    if re.fullmatch(r"[A-Za-z0-9_-]+", conversation_uuid):
        return conversation_uuid
    digest = hashlib.sha256(conversation_uuid.encode("utf-8")).hexdigest()
    return f"uuid-{digest[:24]}"


def extract_claude_chats(
    zip_path: str | Path,
    out_dir: str | Path = "extracted_chats",
) -> list[Path]:
    """Convert a Claude export into stable, database-ready JSON chat files."""
    zip_path = Path(zip_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    if zipfile.is_zipfile(zip_path):
        with zipfile.ZipFile(zip_path, "r") as zf:
            try:
                conv_member = zf.getinfo("conversations.json")
            except KeyError:
                matches = [
                    info
                    for info in zf.infolist()
                    if info.filename.replace("\\", "/").endswith("/conversations.json")
                    or info.filename == "conversations.json"
                ]
                if not matches:
                    raise ValueError("Claude export does not contain conversations.json")
                conv_member = matches[0]

            conversations = json.loads(zf.read(conv_member).decode("utf-8"))
    else:
        conversations = json.loads(zip_path.read_text(encoding="utf-8-sig"))

    if not isinstance(conversations, list):
        raise ValueError("conversations.json must contain a JSON list")

    saved_files = []
    for idx, chat in enumerate(conversations, 1):
        if not isinstance(chat, dict):
            continue

        title = chat.get("name") or chat.get("title")
        if not isinstance(title, str):
            title = None

        conversation_uuid = chat.get("uuid")
        if not isinstance(conversation_uuid, str) or not conversation_uuid.strip():
            conversation_uuid = None
        safe_filename_uuid = _safe_filename_uuid(
            conversation_uuid
            if conversation_uuid is not None
            else _stable_fallback_uuid(chat, idx)
        )

        messages = []
        chat_messages = chat.get("chat_messages")
        if not isinstance(chat_messages, list):
            chat_messages = []

        for msg_idx, msg in enumerate(chat_messages):
            if not isinstance(msg, dict):
                continue

            sender = msg.get("sender", "unknown")
            if not isinstance(sender, str):
                sender = "unknown"
            sender = sender.lower()
            if sender == "human":
                sender = "user"
            elif sender not in {"user", "assistant", "system"}:
                continue

            message_uuid = msg.get("uuid")
            if not isinstance(message_uuid, str) or not message_uuid.strip():
                message_uuid = None

            sent_at = msg.get("created_at") or msg.get("sent_at") or msg.get("updated_at")
            messages.append(
                {
                    "uuid": message_uuid,
                    "role": sender,
                    "content": _text_from_message(msg),
                    "sent_at": sent_at if isinstance(sent_at, str) else None,
                }
            )

        output_data = {
            "export_format": "mindtrace_claude_v2",
            "title": title,
            "uuid": conversation_uuid,
            "created_at": chat.get("created_at"),
            "updated_at": chat.get("updated_at"),
            "messages": messages,
        }

        out_file = out_dir / f"{safe_filename_uuid}.json"
        out_file.write_text(
            json.dumps(output_data, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        saved_files.append(out_file)

    return saved_files
