
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel, Field
from psycopg.errors import UniqueViolation
from api.uploads import router as uploads_router
from api.jobs import router as jobs_router
from api.insights import router as insights_router


from db.auth import create_therapist, get_therapist_by_email
from db.patients import create_patient, get_patients
from api.auth import (
    hash_password,
    verify_password,
    create_access_token,
    get_current_therapist
)

app = FastAPI(title="MindTrace API")
app.include_router(uploads_router)
app.include_router(jobs_router)
app.include_router(insights_router)

class TherapistRegister(BaseModel):
    email: str = Field(min_length=5, max_length=320)
    password: str = Field(min_length=12, max_length=128)


class TherapistLogin(BaseModel):
    email: str
    password: str


class PatientCreate(BaseModel):
    alias: str = Field(min_length=1, max_length=255)


@app.get("/")
def home():
    return {"message": "Welcome to MindTrace API"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}


@app.post("/auth/register", status_code=201)
def register(data: TherapistRegister):
    if "@" not in data.email:
        raise HTTPException(status_code=422, detail="Invalid email")

    try:
        therapist = create_therapist(
            data.email,
            hash_password(data.password)
        )
    except UniqueViolation:
        raise HTTPException(
            status_code=409,
            detail="Email already registered"
        )

    token = create_access_token(therapist[0])

    return {
        "message": "Registration successful",
        "access_token": token,
        "token_type": "bearer"
    }


@app.post("/auth/login")
def login(data: TherapistLogin):
    therapist = get_therapist_by_email(data.email)

    if not therapist or not verify_password(
        data.password, therapist[2]
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password"
        )

    return {
        "access_token": create_access_token(therapist[0]),
        "token_type": "bearer"
    }


@app.post("/patients")
def add_patient(
    patient: PatientCreate,
    therapist_id: int = Depends(get_current_therapist)
):
    result = create_patient(
        therapist_id=therapist_id,
        alias=patient.alias
    )

    return {
        "id": result[0],
        "therapist_id": result[1],
        "alias": result[2],
        "consent_on": result[3]
    }


@app.get("/patients")
def list_patients(
    therapist_id: int = Depends(get_current_therapist)
):
    patients = get_patients(therapist_id)

    return {
        "patients": [
            {
                "id": p[0],
                "alias": p[1],
                "consent_on": p[2]
            }
            for p in patients
        ]
    }
