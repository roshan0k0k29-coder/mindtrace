from db.connection import get_connection
from worker.sentiment import MODEL_NAME, score_messages

DB_BATCH_SIZE = 100


def score_message_batch(upload_id, message_ids, model_name=MODEL_NAME):
    if not isinstance(upload_id, int) or isinstance(upload_id, bool) or upload_id <= 0:
        raise ValueError("upload_id must be a positive integer")
    if not isinstance(message_ids, list):
        raise TypeError("message_ids must be a list")
    if any(
        not isinstance(message_id, int) or isinstance(message_id, bool) or message_id <= 0
        for message_id in message_ids
    ):
        raise ValueError("message_ids must contain positive integers")
    if not message_ids:
        return 0

    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT m.id, m.text
            FROM messages m
            JOIN conversations c ON c.id = m.conversation_id
            WHERE c.upload_id = %s
              AND m.role = 'user'
              AND m.id = ANY(%s)
              AND NOT EXISTS (
                  SELECT 1 FROM sentiment_scores s
                  WHERE s.message_id = m.id AND s.model = %s
              )
            ORDER BY m.id
            """,
            (upload_id, message_ids, model_name),
        ).fetchall()
        if not rows:
            return 0

        conn.commit()
        results = score_messages([text for _, text in rows])
        if len(results) != len(rows) or any(result is None for result in results):
            raise RuntimeError(
                "Sentiment scorer returned an invalid result for the requested messages"
            )

        with conn.cursor() as cur:
            for (message_id, _), result in zip(rows, results):
                cur.execute(
                    """
                    INSERT INTO sentiment_scores (message_id, model, label, score)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (message_id, model) DO NOTHING
                    """,
                    (message_id, result["model"], result["label"], result["score"]),
                )
        return len(rows)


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
            if len(results) != len(rows):
                raise RuntimeError(
                    "Sentiment scorer returned a different number of results than messages"
                )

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