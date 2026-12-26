import json
from pathlib import Path
from db.connection import get_connection

VALID_ROLES = {"user", "assistant", "system"}

def load_folder(
    extracted_dir: str | Path = "extracted_chats",
    upload_id: int = 1,
    platform: str = "claude",
) -> None:
    folder = Path(extracted_dir)
    # Skip raw archive files like conversations.json if extractall() left them behind
    json_files = sorted(
        p for p in folder.glob("*.json") if p.name != "conversations.json"
    )

    with get_connection() as conn:
        with conn.cursor() as cur:
            for path in json_files:
                chat = json.loads(path.read_text(encoding="utf-8"))
                if not isinstance(chat, dict) or "messages" not in chat:
                    continue

                conv_uuid = chat.get("uuid")
                started_at = chat.get("created_at")
                title = chat.get("title")

                cur.execute(
                    """
                    INSERT INTO conversations (
                        upload_id, platform, title, external_id, started_at
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (upload_id, external_id) DO UPDATE
                        SET title = EXCLUDED.title,
                            started_at = EXCLUDED.started_at
                    RETURNING id
                    """,
                    (upload_id, platform, title, conv_uuid, started_at),
                )
                conversation_id = cur.fetchone()[0]

                for idx, msg in enumerate(chat["messages"]):
                    role = msg.get("role")
                    if role == "human":
                        role = "user"
                    if role not in VALID_ROLES:
                        continue

                    text = msg.get("content") or ""
                    msg_external_id = f"{conv_uuid}:{idx}"

                    cur.execute(
                        """
                        INSERT INTO messages (
                            conversation_id, role, text, sent_at, external_id
                        )
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (conversation_id, external_id) DO NOTHING
                        """,
                        (conversation_id, role, text, started_at, msg_external_id),
                    )

if __name__ == "__main__":
    load_folder("extracted_chats", upload_id=1, platform="claude")