
from db.connection import get_connection


def create_patient(therapist_id: int, alias: str, consent_on=None):
    with get_connection() as conn:
        patient = conn.execute(
            """
            INSERT INTO patients (therapist_id, alias, consent_on)
            VALUES (%s, %s, %s)
            RETURNING id, therapist_id, alias, consent_on
            """,
            (therapist_id, alias, consent_on)
        ).fetchone()

        return patient

def get_patients(therapist_id: int):
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT id, alias, consent_on
            FROM patients
            WHERE therapist_id = %s
            ORDER BY id DESC
            """,
            (therapist_id,)
        ).fetchall()
