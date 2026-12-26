#For CLAUDE chat
import json
import zipfile
from pathlib import Path

#Flaw maybe: If you upload chats again, the coversation json files would be overwritten with old chats and the new chats in that claude instance
#but if client changes the chat instance name after uploading, the next time they upload a new file would be created - Space Wastage for the same chat
#Find a fix immediately

def extract_claude_chats(zip_path: str | Path, out_dir: str | Path = "extracted_chats") -> list[Path]:
    """
    Extracts chats and converts each chat into a json file with `role`: user or `role`: assisstant
    Breif structure of the file (example):
    {
     "title": "Accidental consumption before eating",
     "uuid": "665f0b89-bb5a-4994-9085-d85345495ce4",
     "created_at": "2026-09-01T04:57:01.989851Z",
     "messages": [
        {
          "role": "user",
          "content": "I ate this before food by accident this"
        },
        {
          "role": "assistant",
          "content": "This is just a reassurance question about taking a multivitamin with ginseng and ginkgo before food instead of after—not a safety concern, and…Taking it on an empty stomach isn't dangerous — you don't need to worry. Worst case with a multivitamin like this (especially with the iron, zinc, and vitamin C in it) is mild nausea, stomach upset, or a bit of acidity, since some of these nutrients can irritate an empty stomach.\n\nA few practical notes:\n- If you start feeling queasy, eat something soon — that'll usually settle it.\n- No need to skip today's dose or take an extra one tomorrow to \"make up\" for it — just resume the normal after-food routine going forward.\n- If you develop significant vomiting, severe stomach pain, or anything that feels off beyond mild discomfort, that's worth a call to a doctor or pharmacist — but that would be unusual from a single dose taken this way.\n\nYou're fine — just eat normally and carry on as usual tomorrow."
        }
      ]
    }
    """
    zip_path = Path(zip_path)
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path, "r") as zf:
        zf.extractall(out_dir)

    conv_file = out_dir / "conversations.json"
    conversations = json.loads(conv_file.read_text(encoding="utf-8"))
    saved_files = []

    for idx, chat in enumerate(conversations, 1):
        title = chat.get("name") or f"untitled_{idx}"
        safe_name = "".join(c if c.isalnum() or c in " -_" else "_" for c in title).strip()
        messages = []

        for msg in chat.get("chat_messages", []):
            sender = msg.get("sender", "unknown").lower()
            if sender == "human":
                sender = "user"
            text = msg.get("text", "")
            if not text and "content" in msg:
                text = "\n".join(
                    block.get("text", "")
                    for block in msg["content"]
                    if block.get("type") == "text"
                )
            messages.append({
                "role": sender,
                "content": text
            })

        output_data = {
            "title": title,
            "uuid": chat.get("uuid"),
            "created_at": chat.get("created_at"),
            "messages": messages
        }

        out_file = out_dir / f"{safe_name}.json"
        out_file.write_text(
            json.dumps(output_data, indent=2, ensure_ascii=False),
            encoding="utf-8"
        )
        saved_files.append(out_file)

    return saved_files


# if __name__ == "__main__":
#     saved = extract_claude_chats("conversations-000.zip", "extracted_chats")
#     print(f"Saved {len(saved)} chat files.")