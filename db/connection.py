import os
from pathlib import Path

from dotenv import load_dotenv

# Read the .env file in the repo root
load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def get_connection():
    try:
        import psycopg
    except ModuleNotFoundError as exc:
        raise ModuleNotFoundError(
            "PostgreSQL support is missing. Install dependencies with "
            "'python3 -m pip install -r worker/requirements.txt'"
        ) from exc

    return psycopg.connect(
        host=os.getenv("POSTGRES_HOST", "localhost"),
        port=os.getenv("POSTGRES_PORT", "5432"),
        user=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        dbname=os.environ["POSTGRES_DB"],
    )