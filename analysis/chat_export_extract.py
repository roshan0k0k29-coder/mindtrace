import hashlib
import json
import re
import tarfile
import zipfile
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path

try:
    from .claude_chat_extract import extract_claude_chats
except ImportError:
    from claude_chat_extract import extract_claude_chats


_PLATFORMS = {"chatgpt", "claude", "gemini"}
_GEMINI_TIMEZONES = {
    "UTC": 0,
    "GMT": 0,
    "WET": 0,
    "WEST": 1,
    "CET": 1,
    "CEST": 2,
    "EET": 2,
    "EEST": 3,
    "IST": 5.5,
    "PST": -8,
    "PDT": -7,
    "MST": -7,
    "MDT": -6,
    "CST": -6,
    "CDT": -5,
    "EST": -5,
    "EDT": -4,
}


def _safe_filename_uuid(conversation_uuid: str) -> str:
    if re.fullmatch(r"[A-Za-z0-9_-]+", conversation_uuid):
        return conversation_uuid
    digest = hashlib.sha256(conversation_uuid.encode("utf-8")).hexdigest()
    return f"uuid-{digest[:24]}"


def _fallback_uuid(platform: str, chat: dict, index: int) -> str:
    identity = {
        "title": chat.get("title") or chat.get("name") or f"untitled_{index}",
        "created_at": chat.get("created_at") or chat.get("create_time"),
        "index": index,
    }
    digest = hashlib.sha256(
        json.dumps(identity, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()
    return f"{platform}-fallback-{digest[:24]}"


def _read_export(source: Path, platform: str):
    if zipfile.is_zipfile(source):
        with zipfile.ZipFile(source, "r") as archive:
            members = [
                info
                for info in archive.infolist()
                if not info.is_dir() and info.filename.lower().endswith(".json")
            ]
            candidates = {
                "claude": ("conversations.json",),
                "chatgpt": ("conversations.json", "conversation.json"),
                "gemini": (
                    "conversations.json",
                    "gemini_conversations.json",
                    "gemini apps/my activity.json",
                    "my activity.json",
                    "activity.json",
                ),
            }[platform]
            selected = None
            for name in candidates:
                matches = [
                    info
                    for info in members
                    if info.filename.replace("\\", "/").lower().endswith(name)
                ]
                if matches:
                    selected = matches[0]
                    break
            if selected is None and len(members) == 1:
                selected = members[0]
            if selected is None:
                raise ValueError(
                    f"{platform} export archive does not contain a recognized JSON conversation file"
                )
            contents = archive.read(selected)
    else:
        contents = source.read_bytes()
    return json.loads(contents.decode("utf-8-sig"))


def _read_gemini_activity_html(source: Path):
    if source.suffix.lower() == ".html":
        return source.read_text(encoding="utf-8-sig")

    target_suffix = "my activity/gemini apps/my activity.html"
    if zipfile.is_zipfile(source):
        with zipfile.ZipFile(source, "r") as archive:
            members = [
                info
                for info in archive.infolist()
                if not info.is_dir() and info.filename.replace("\\", "/").lower().endswith(target_suffix)
            ]
            if members:
                return archive.read(members[0]).decode("utf-8-sig")

    if tarfile.is_tarfile(source):
        with tarfile.open(source, "r:*") as archive:
            members = [
                member
                for member in archive.getmembers()
                if member.isfile()
                and member.name.replace("\\", "/").lower().endswith(target_suffix)
            ]
            if members:
                content = archive.extractfile(members[0])
                if content is not None:
                    return content.read().decode("utf-8-sig")
    return None


class _GeminiActivityHTMLParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.entries = []
        self.current_entry = None
        self.div_depth = 0
        self.active_segments = []

    def handle_starttag(self, tag, attrs):
        if tag == "div":
            classes = set(dict(attrs).get("class", "").lower().split())
            if self.current_entry is None:
                if "outer-cell" not in classes:
                    return
                self.current_entry = {"segments": []}
                self.div_depth = 1
                return

            self.div_depth += 1
            if "mdl-typography--body-1" in classes:
                kind = "body"
            elif "mdl-typography--caption" in classes:
                kind = "caption"
            else:
                return
            segment = {"kind": kind, "depth": self.div_depth, "parts": []}
            self.current_entry["segments"].append(segment)
            self.active_segments.append(segment)
        elif tag == "br" and self.active_segments:
            self.active_segments[-1]["parts"].append("\n")

    def handle_endtag(self, tag):
        if tag != "div" or self.current_entry is None:
            return
        if self.active_segments and self.active_segments[-1]["depth"] == self.div_depth:
            self.active_segments.pop()
        self.div_depth -= 1
        if self.div_depth == 0:
            self.entries.append(self.current_entry)
            self.current_entry = None
            self.active_segments = []

    def handle_data(self, data):
        if self.active_segments:
            self.active_segments[-1]["parts"].append(data)


def _clean_html_text(value):
    value = re.sub(r"[ \t\f\v]+", " ", value)
    return re.sub(r"\n\s*", "\n", value).strip()


def _gemini_timestamp(segments):
    pattern = re.compile(
        r"\b(\d{1,2} [A-Za-z]{3} \d{4}, \d{2}:\d{2}:\d{2}) ([A-Z]{2,5})\b"
    )
    for segment in segments:
        if segment["kind"] != "caption":
            continue
        match = pattern.search(_clean_html_text("".join(segment["parts"])))
        if not match:
            continue
        timezone_name = match.group(2)
        offset_hours = _GEMINI_TIMEZONES.get(timezone_name)
        if offset_hours is None:
            continue
        try:
            timestamp = datetime.strptime(match.group(1), "%d %b %Y, %H:%M:%S")
        except ValueError:
            continue
        offset = timedelta(hours=offset_hours)
        return timestamp.replace(tzinfo=timezone(offset)).isoformat().replace("+00:00", "Z")
    return None


def _gemini_html_conversations(html):
    parser = _GeminiActivityHTMLParser()
    parser.feed(html)
    conversations = []
    prompt_pattern = re.compile(r"^(?:Prompted\s+|Asked Gemini:\s*)(.*)$", re.IGNORECASE | re.DOTALL)
    for entry in parser.entries:
        segments = [
            (segment["kind"], _clean_html_text("".join(segment["parts"])))
            for segment in entry["segments"]
        ]
        body_segments = [(index, text) for index, (kind, text) in enumerate(segments) if kind == "body" and text]
        prompt_index = None
        prompt = None
        for index, text in body_segments:
            match = prompt_pattern.match(text)
            if match:
                prompt_index = index
                prompt = match.group(1).strip()
                break
        if prompt is None:
            continue

        response = "\n".join(
            text
            for index, text in body_segments
            if index > prompt_index and not text.lower().startswith("products:")
        )
        conversations.append(
            {
                "title": None,
                "prompt": prompt,
                "response": response or None,
                "time": _gemini_timestamp(entry["segments"]),
            }
        )
    if not conversations:
        raise ValueError("Gemini activity HTML does not contain any recognized prompt entries")
    return conversations


def _as_conversations(payload):
    if isinstance(payload, list):
        return payload
    if not isinstance(payload, dict):
        raise ValueError("Conversation export must contain a JSON object or list")
    for key in ("conversations", "chats", "threads"):
        conversations = payload.get(key)
        if isinstance(conversations, list):
            return conversations
    if any(isinstance(payload.get(key), list) for key in ("messages", "mapping", "chat_messages", "turns")):
        return [payload]
    raise ValueError("Conversation export does not contain a recognized conversation list")


def _text(value) -> str:
    if isinstance(value, str):
        return value
    if isinstance(value, list):
        return "\n".join(part for part in (_text(item) for item in value) if part)
    if isinstance(value, dict):
        for key in ("text", "parts", "content"):
            if key in value:
                return _text(value[key])
    return ""


def _timestamp(value):
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return datetime.fromtimestamp(value, tz=timezone.utc).isoformat().replace("+00:00", "Z")
        except (OverflowError, OSError, ValueError):
            return None
    if isinstance(value, str):
        return value
    return None


def _message_role(value):
    if not isinstance(value, str):
        return None
    role = value.lower()
    if role in {"human", "user"}:
        return "user"
    if role in {"assistant", "model", "gemini"}:
        return "assistant"
    if role == "system":
        return "system"
    return None


def _normalized_message(message: dict, role=None):
    author = message.get("author")
    if isinstance(author, dict):
        author = author.get("role")
    role = _message_role(role or author or message.get("role") or message.get("sender"))
    if role is None:
        return None
    content = message.get("content")
    if content is None:
        content = message.get("text")
    normalized = {
        "uuid": message.get("uuid") or message.get("id"),
        "role": role,
        "content": _text(content),
        "sent_at": _timestamp(
            message.get("sent_at")
            or message.get("created_at")
            or message.get("create_time")
            or message.get("timestamp")
        ),
    }
    metadata = message.get("metadata")
    if isinstance(metadata, dict) and isinstance(metadata.get("model_slug"), str):
        normalized["model"] = metadata["model_slug"]
    return normalized


def _chatgpt_messages(chat):
    direct_messages = chat.get("messages")
    if isinstance(direct_messages, list):
        return [
            normalized
            for message in direct_messages
            if isinstance(message, dict)
            for normalized in [_normalized_message(message)]
            if normalized is not None
        ]

    mapping = chat.get("mapping")
    if not isinstance(mapping, dict):
        return []
    current_node = chat.get("current_node")
    if isinstance(current_node, str) and current_node in mapping:
        ordered_messages = []
        visited = set()
        node_id = current_node
        while node_id in mapping and node_id not in visited:
            visited.add(node_id)
            node = mapping[node_id]
            if isinstance(node, dict):
                message = node.get("message")
                if isinstance(message, dict):
                    metadata = message.get("metadata")
                    hidden = (
                        isinstance(metadata, dict)
                        and metadata.get("is_visually_hidden_from_conversation") is True
                    )
                    normalized = None if hidden else _normalized_message(message)
                    if normalized is not None:
                        ordered_messages.append(normalized)
                parent = node.get("parent")
                node_id = parent if isinstance(parent, str) else None
            else:
                node_id = None
        return list(reversed(ordered_messages))

    ordered = []
    for insertion_order, node in enumerate(mapping.values()):
        if not isinstance(node, dict) or not isinstance(node.get("message"), dict):
            continue
        message = node["message"]
        normalized = _normalized_message(message)
        if normalized is None:
            continue
        timestamp = message.get("create_time")
        try:
            sort_time = float(timestamp)
        except (TypeError, ValueError):
            sort_time = float("inf")
        ordered.append((sort_time, insertion_order, normalized))
    ordered.sort(key=lambda item: (item[0], item[1]))
    return [message for _, _, message in ordered]


def _gemini_activity_messages(chat):
    details = chat.get("details")
    detail_values = {}
    if isinstance(details, list):
        for detail in details:
            if isinstance(detail, dict) and isinstance(detail.get("name"), str):
                detail_values[detail["name"].strip().lower()] = detail.get("value")

    prompt = next(
        (
            value
            for key in ("prompt", "query", "user prompt", "user input")
            if (value := detail_values.get(key) or chat.get(key.replace(" ", "_")))
        ),
        None,
    )
    response = next(
        (
            value
            for key in ("response", "answer", "assistant response", "model response")
            if (value := detail_values.get(key) or chat.get(key.replace(" ", "_")))
        ),
        None,
    )
    title = chat.get("title")
    if prompt is None and isinstance(title, str) and title.lower().startswith("asked gemini:"):
        prompt = title.partition(":")[2].strip()

    messages = []
    if prompt is not None:
        messages.append(
            {
                "uuid": None,
                "role": "user",
                "content": _text(prompt),
                "sent_at": _timestamp(chat.get("time") or chat.get("created_at")),
            }
        )
    if response is not None:
        messages.append(
            {
                "uuid": None,
                "role": "assistant",
                "content": _text(response),
                "sent_at": _timestamp(chat.get("time") or chat.get("created_at")),
            }
        )
    return messages


def _normalize_conversation(chat: dict, platform: str, index: int):
    title = chat.get("title") or chat.get("name")
    if not isinstance(title, str):
        title = None
    conversation_uuid = next(
        (
            value
            for key in ("uuid", "conversation_id", "conversationId", "chat_id", "chatId", "id")
            if isinstance((value := chat.get(key)), str) and value.strip()
        ),
        None,
    )
    if platform == "chatgpt":
        messages = _chatgpt_messages(chat)
    elif platform == "gemini":
        raw_messages = next(
            (
                chat.get(key)
                for key in ("messages", "turns", "chat_messages")
                if isinstance(chat.get(key), list)
            ),
            None,
        )
        if raw_messages is not None:
            messages = [
                normalized
                for message in raw_messages
                if isinstance(message, dict)
                for normalized in [_normalized_message(message)]
                if normalized is not None
            ]
        else:
            messages = _gemini_activity_messages(chat)
    else:
        raise ValueError(f"Unsupported chat export format: {platform}")
    return {
        "export_format": f"mindtrace_{platform}_v1",
        "title": title,
        "uuid": conversation_uuid or _fallback_uuid(platform, chat, index),
        "created_at": _timestamp(
            chat.get("created_at") or chat.get("create_time") or chat.get("time")
        ),
        "updated_at": _timestamp(chat.get("updated_at") or chat.get("update_time")),
        "messages": messages,
    }


def extract_chat_export(
    input_path: str | Path,
    out_dir: str | Path = "extracted_chats",
    platform: str = "claude",
) -> list[Path]:
    """Normalize a supported platform export from an archive or conversation file."""
    platform = platform.strip().lower()
    if platform not in _PLATFORMS:
        raise ValueError(f"Unsupported chat export format: {platform}")
    source = Path(input_path)
    if not source.is_file():
        raise FileNotFoundError(f"Chat export not found: {source}")
    if platform == "claude":
        return extract_claude_chats(source, out_dir)

    html = _read_gemini_activity_html(source) if platform == "gemini" else None
    conversations = (
        _gemini_html_conversations(html)
        if html is not None
        else _as_conversations(_read_export(source, platform))
    )
    output_dir = Path(out_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    saved_files = []
    for index, chat in enumerate(conversations, 1):
        if not isinstance(chat, dict):
            continue
        normalized = _normalize_conversation(chat, platform, index)
        filename = _safe_filename_uuid(normalized["uuid"])
        output_file = output_dir / f"{filename}.json"
        output_file.write_text(
            json.dumps(normalized, indent=2, ensure_ascii=False),
            encoding="utf-8",
        )
        saved_files.append(output_file)
    return saved_files
