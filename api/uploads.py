
import os
from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException

from api.auth import get_current_therapist
from db.connection import get_connection
from db.uploads import create_upload

router = APIRouter(prefix="/uploads", tags=["Uploads"])

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "uploads"
MAX_SIZE = 50 * 1024 * 1024
ALLOWED = {"chatgpt", "claude", "gemini"}


@router.post("")
async def upload_export(
    patient_id: int = Form(...),
    platform: str = Form(...),
    file: UploadFile = File(...),
    therapist_id: int = Depends(get_current_therapist)
):
    if platform not in ALLOWED:
        raise HTTPException(400, "Unsupported platform")

    with get_connection() as conn:
        owner = conn.execute(
            "SELECT id FROM patients WHERE id=%s AND therapist_id=%s",
            (patient_id, therapist_id)
        ).fetchone()

    if not owner:
        raise HTTPException(404, "Patient not found")

    UPLOAD_DIR.mkdir(exist_ok=True)

    upload_id = str(uuid4())
    extension = Path(file.filename or "").suffix.lower()

    if extension not in {".json", ".zip"}:
        raise HTTPException(400, "Only JSON and ZIP files are accepted")

    file_key = f"{patient_id}/{upload_id}{extension}"
    destination = UPLOAD_DIR / file_key
    destination.parent.mkdir(parents=True, exist_ok=True)

    size = 0
    try:
        with destination.open("wb") as output:
            while chunk := await file.read(1024 * 1024):
                size += len(chunk)
                if size > MAX_SIZE:
                    raise HTTPException(413, "File exceeds 50 MB")
                output.write(chunk)

        record = create_upload(patient_id, platform, file_key)

    except Exception:
        destination.unlink(missing_ok=True)
        raise
    finally:
        await file.close()

    return {
        "upload_id": record[0],
        "patient_id": record[1],
        "platform": record[2],
        "file_key": record[3],
        "uploaded_at": record[4]
    }

