from db.connection import get_connection
from worker.sentiment import MODEL_NAME, score_messages

DB_BATCH_SIZE = 100


def main(batch_size=DB_BATCH_SIZE):
    if not isinstance(batch_size, int) or isinstance(batch_size, bool) or batch_size <= 0:
        raise ValueError("batch_size must be a positive integer")

    with get_connection() as conn:
        scored_count = 0
        while True:
            # Skip messages already scored, and fetch a bounded batch at a time.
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
                LIMIT %s
                """,
                (MODEL_NAME, batch_size),
            ).fetchall()

            if not rows:
                break

            results = score_messages([text for _, text in rows])

            with conn.cursor() as cur:
                for (message_id, _), result in zip(rows, results):
                    if result is None:
                        continue
                    cur.execute(
                        "INSERT INTO sentiment_scores (message_id, model, label, score) "
                        "VALUES (%s, %s, %s, %s) "
                        "ON CONFLICT (message_id, model) DO NOTHING",
                        (message_id, result["model"], result["label"], result["score"]),
                    )
                    print(message_id, result["label"], round(result["score"], 2))
                    scored_count += 1

        if scored_count == 0:
            print("Nothing new to score.")
            return

        print(f"Done. Scored {scored_count} messages.")


if __name__ == "__main__":
    main()