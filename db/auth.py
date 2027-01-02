
from db.connection import get_connection


def create_therapist(email: str, password_hash: str):
    with get_connection() as conn:
        return conn.execute(
            """
            INSERT INTO therapists (email, password_hash)
            VALUES (%s, %s)
            RETURNING id, email
            """,
            (email, password_hash)
        ).fetchone()


def get_therapist_by_email(email: str):
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT id, email, password_hash
            FROM therapists
            WHERE email = %s
            """,
            (email,)
        ).fetchone()

