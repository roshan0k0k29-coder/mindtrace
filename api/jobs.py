
from fastapi import APIRouter, Depends, HTTPException

from api.auth import get_current_therapist
from db.connection import get_connection
from db.jobs import create_job, get_job

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.post("/{upload_id}", status_code=201)
def start_job(
    upload_id: int,
    therapist_id: int = Depends(get_current_therapist)
):
    with get_connection() as conn:
        upload = conn.execute(
            """
            SELECT u.id FROM uploads u
            JOIN patients p ON p.id = u.patient_id
            WHERE u.id = %s AND p.therapist_id = %s
            """,
            (upload_id, therapist_id)
        ).fetchone()

    if not upload:
        raise HTTPException(404, "Upload not found")

    job = create_job(upload_id)
    return {"job_id": job[0], "status": job[2], "progress": job[3]}


@router.get("/{job_id}")
def job_status(
    job_id: int,
    therapist_id: int = Depends(get_current_therapist)
):
    job = get_job(job_id)

    if not job:
        raise HTTPException(404, "Job not found")

    with get_connection() as conn:
        owner = conn.execute(
            """
            SELECT 1 FROM uploads u
            JOIN patients p ON p.id = u.patient_id
            WHERE u.id = %s AND p.therapist_id = %s
            """,
            (job[1], therapist_id)
        ).fetchone()

    if not owner:
        raise HTTPException(404, "Job not found")

    return {
        "job_id": job[0],
        "upload_id": job[1],
        "status": job[2],
        "progress": job[3],
        "error": job[4]
    }

