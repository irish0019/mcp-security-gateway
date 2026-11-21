from contextlib import closing
import sqlite3
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware


DATABASE_PATH = Path(__file__).resolve().with_name("enterprise.db")
API_KEY = "admin_secret_2026"

app = FastAPI(title="Enterprise Admin API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def verify_api_key(api_key: str | None = Header(default=None, alias="x-api-key")) -> None:
    if api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Invalid or missing API key")


def load_audit_logs() -> list[dict]:
    try:
        with closing(sqlite3.connect(DATABASE_PATH)) as connection:
            connection.row_factory = sqlite3.Row
            logs = connection.execute(
                """
                SELECT timestamp, client_id, tool_name, raw_input, sanitized_input,
                       status, execution_time_ms
                FROM audit_logs
                ORDER BY timestamp DESC
                LIMIT 50
                """
            ).fetchall()
    except sqlite3.Error as exc:
        raise HTTPException(status_code=500, detail="Unable to read audit log") from exc
    return [dict(log) for log in logs]


def load_audit_stats() -> dict[str, int | str | None]:
    try:
        with closing(sqlite3.connect(DATABASE_PATH)) as connection:
            stats = connection.execute(
                """
                SELECT COUNT(*) AS total_requests,
                       COUNT(
                           CASE
                               WHEN LOWER(status) LIKE '%blocked%'
                                 OR LOWER(status) LIKE '%rejected%'
                                 OR LOWER(status) LIKE '%rate limit%'
                               THEN 1
                           END
                       ) AS blocked_requests,
                       MAX(timestamp) AS last_execution
                FROM audit_logs
                """
            ).fetchone()
    except sqlite3.Error as exc:
        raise HTTPException(status_code=500, detail="Unable to read audit statistics") from exc
    return {
        "total_requests": stats[0],
        "blocked_requests": stats[1],
        "last_execution": stats[2],
    }


def check_database_health() -> dict[str, str]:
    try:
        with closing(sqlite3.connect(DATABASE_PATH)) as connection:
            connection.execute("SELECT 1").fetchone()
    except sqlite3.Error as exc:
        raise HTTPException(status_code=503, detail="Database unavailable") from exc
    return {"status": "healthy", "database": "connected"}


@app.get("/api/health")
def get_health() -> dict[str, str]:
    return check_database_health()


@app.get("/api/logs")
def get_logs(_: None = Depends(verify_api_key)) -> list[dict]:
    return load_audit_logs()


@app.get("/api/stats")
def get_stats(_: None = Depends(verify_api_key)) -> dict[str, int | str | None]:
    return load_audit_stats()
