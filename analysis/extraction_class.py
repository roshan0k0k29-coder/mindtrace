from pathlib import Path

from claude_chat_extract import extract_claude_chats

class ChatExtractor:
    def __init__(self):
        self.chats = None

    def claude_extract(zip_path: str | Path, out_dir: str | Path = "extracted_chats") -> list[Path]:
        return extract_claude_chats(zip_path, out_dir)