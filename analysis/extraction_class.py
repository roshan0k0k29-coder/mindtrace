from pathlib import Path

try:
    from .claude_chat_extract import extract_claude_chats
except ImportError:
    from claude_chat_extract import extract_claude_chats


class ChatExtractor:
    @staticmethod
    def claude_extract(
        zip_path: str | Path,
        out_dir: str | Path = "extracted_chats",
    ) -> list[Path]:
        return extract_claude_chats(zip_path, out_dir)
