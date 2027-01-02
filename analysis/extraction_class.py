from pathlib import Path

try:
    from .chat_export_extract import extract_chat_export
    from .claude_chat_extract import extract_claude_chats
except ImportError:
    from chat_export_extract import extract_chat_export
    from claude_chat_extract import extract_claude_chats


class ChatExtractor:
    def __init__(self, llm: str = "claude"):
        self.llm = llm

    def extract(
        self,
        input_path: str | Path,
        out_dir: str | Path = "extracted_chats",
    ) -> list[Path]:
        return extract_chat_export(input_path, out_dir, platform=self.llm)

    def claude_extract(
        self,
        zip_path: str | Path,
        out_dir: str | Path = "extracted_chats",
    ) -> list[Path]:
        if self.llm.strip().lower() == "claude":
            return extract_claude_chats(zip_path, out_dir)
        raise ValueError(f"Unsupported chat export format: {self.llm}")