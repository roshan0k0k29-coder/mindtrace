
from db.connection import get_connection


def create_upload(patient_id: int, platform: str, file_key: str):
    with get_connection() as conn:
        return conn.execute(
            """
            INSERT INTO uploads (patient_id, platform, file_key)
            VALUES (%s, %s, %s)
            RETURNING id, patient_id, platform, file_key, uploaded_at
            """,
            (patient_id, platform, file_key)
        ).fetchone()


def get_upload(upload_id: int):
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT id, patient_id, platform, file_key, uploaded_at
            FROM uploads WHERE id = %s
            """,
            (upload_id,)
        ).fetchone()

