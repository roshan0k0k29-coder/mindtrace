from pathlib import Path

try:
    from .claude_chat_extract import extract_claude_chats
except ImportError:
    from claude_chat_extract import extract_claude_chats


class ChatExtractor:
    def __init__(self, llm):
        self.llm = llm
    
    @staticmethod
    def claude_extract(
        self,
        zip_path: str | Path,
        out_dir: str | Path = "extracted_chats",
    ) -> list[Path]:
        if self.llm.strip().lower() == "claude":
            return extract_claude_chats(zip_path, out_dir)
        else:
            return None