from db.connection import get_connection
from worker.sentiment import MODEL_NAME, score_messages


def main():
    with get_connection() as conn:
        # Only user messages, and only ones not scored yet by this model
        rows = conn.execute(
            """
            SELECT m.id, m.text
            FROM messages m
            WHERE m.role = 'user'
              AND NOT EXISTS (
                  SELECT 1 FROM sentiment_scores s
                  WHERE s.message_id = m.id AND s.model = %s
              )
            ORDER BY m.id
            """,
            (MODEL_NAME,),
        ).fetchall()

        if not rows:
            print("Nothing new to score.")
            return

        results = score_messages([text for _, text in rows])

        with conn.cursor() as cur:
            for (message_id, _), r in zip(rows, results):
                if r is None:
                    continue
                cur.execute(
                    "INSERT INTO sentiment_scores (message_id, model, label, score) "
                    "VALUES (%s, %s, %s, %s) "
                    "ON CONFLICT (message_id, model) DO NOTHING",
                    (message_id, r["model"], r["label"], r["score"]),
                )
                print(message_id, r["label"], round(r["score"], 2))

        print(f"Done. Scored {len(rows)} messages.")


main()