
from db.connection import get_connection


def get_patient_insights(patient_id: int, therapist_id: int):
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT i.id, i.category, i.period_type,
                   i.period_start, i.summary, i.model
            FROM insights i
            JOIN patients p ON p.id = i.patient_id
            WHERE i.patient_id = %s AND p.therapist_id = %s
            ORDER BY i.period_start DESC
            """,
            (patient_id, therapist_id)
        ).fetchall()


def get_insight_evidence(insight_id: int, therapist_id: int):
    with get_connection() as conn:
        return conn.execute(
            """
            SELECT e.id, e.char_start, e.char_end, e.quote,
                   m.sent_at, m.role, c.platform, c.title
            FROM evidence e
            JOIN insights i ON i.id = e.insight_id
            JOIN patients p ON p.id = i.patient_id
            JOIN messages m ON m.id = e.message_id
            JOIN conversations c ON c.id = m.conversation_id
            WHERE e.insight_id = %s AND p.therapist_id = %s
            ORDER BY m.sent_at
            """,
            (insight_id, therapist_id)
        ).fetchall()

