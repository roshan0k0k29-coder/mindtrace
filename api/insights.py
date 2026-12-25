
from fastapi import APIRouter, Depends, HTTPException

from api.auth import get_current_therapist
from db.insights import get_patient_insights, get_insight_evidence

router = APIRouter(prefix="/insights", tags=["Insights"])


@router.get("/patients/{patient_id}")
def patient_insights(
    patient_id: int,
    therapist_id: int = Depends(get_current_therapist)
):
    rows = get_patient_insights(patient_id, therapist_id)

    return {
        "insights": [
            {
                "id": r[0],
                "category": r[1],
                "period_type": r[2],
                "period_start": r[3],
                "summary": r[4],
                "model": r[5]
            }
            for r in rows
        ]
    }


@router.get("/{insight_id}/evidence")
def insight_evidence(
    insight_id: int,
    therapist_id: int = Depends(get_current_therapist)
):
    rows = get_insight_evidence(insight_id, therapist_id)

    if not rows:
        return {"evidence": []}

    return {
        "evidence": [
            {
                "id": r[0],
                "char_start": r[1],
                "char_end": r[2],
                "quote": r[3],
                "sent_at": r[4],
                "role": r[5],
                "platform": r[6],
                "conversation_title": r[7]
            }
            for r in rows
        ]
    }

