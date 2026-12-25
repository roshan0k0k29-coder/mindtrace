from datetime import date, datetime, timedelta, timezone

from db.connection import get_connection

MESSAGES = [
    ("user", "I feel really hopeless today, nothing seems to work out."),
    ("assistant", "I'm sorry you're feeling this way. Do you want to talk about it?"),
    ("user", "I failed my exam and I think everyone is disappointed in me."),
    ("assistant", "That sounds painful. One exam does not define you."),
    ("user", "Thanks, that helps a little. I went for a walk and felt calmer."),
    ("user", "I had a great day with my friends, we laughed a lot."),
    ("user", "I went to the shop to buy milk."),
    ("user", "I can't sleep again and I feel so alone."),
]


def main():
    with get_connection() as conn:
        exists = conn.execute(
            "SELECT 1 FROM therapists WHERE email = %s", ("test@example.com",)
        ).fetchone()
        if exists:
            print("Fake data already exists. Nothing to do.")
            return

        therapist_id = conn.execute(
            "INSERT INTO therapists (email, password_hash) VALUES (%s, %s) RETURNING id",
            ("test@example.com", "not-a-real-hash"),
        ).fetchone()[0]

        patient_id = conn.execute(
            "INSERT INTO patients (therapist_id, alias, consent_on) VALUES (%s, %s, %s) RETURNING id",
            (therapist_id, "Test Patient A", date.today()),
        ).fetchone()[0]

        upload_id = conn.execute(
            "INSERT INTO uploads (patient_id, platform, file_key) VALUES (%s, %s, %s) RETURNING id",
            (patient_id, "chatgpt", "fake/test_export.json"),
        ).fetchone()[0]

        start = datetime.now(timezone.utc) - timedelta(days=14)
        conversation_id = conn.execute(
            "INSERT INTO conversations (upload_id, platform, title, started_at) "
            "VALUES (%s, %s, %s, %s) RETURNING id",
            (upload_id, "chatgpt", "Fake test conversation", start),
        ).fetchone()[0]

        with conn.cursor() as cur:
            for i, (role, text) in enumerate(MESSAGES):
                cur.execute(
                    "INSERT INTO messages (conversation_id, role, text, sent_at, external_id) "
                    "VALUES (%s, %s, %s, %s, %s)",
                    (conversation_id, role, text, start + timedelta(days=2 * i), f"fake-{i}"),
                )
        print(f"Inserted fake data: {len(MESSAGES)} messages.")


main()