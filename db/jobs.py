
from db.connection import get_connection


def create_job(upload_id: int):
    with get_connection() as conn:
        return conn.execute(
            """
            INSERT INTO jobs (upload_id)
            VALUES (%s)
            RETURNING id, upload_id, status, progress
            """,
            (upload_id,)
        ).fetchone()


def get_job(job_id: int):
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT j.id, j.upload_id, j.status, j.progress, j.error
            FROM jobs j
            JOIN uploads u ON u.id = j.upload_id
            JOIN patients p ON p.id = u.patient_id
            WHERE j.id = %s
            """,
            (job_id,)
        ).fetchone()

