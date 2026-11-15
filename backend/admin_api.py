from contextlib import closing
import sqlite3
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware


DATABASE_PATH = Path(__file__).resolve().with_name("enterprise.db")

app = FastAPI(title="Enterprise Admin API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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


def load_audit_stats() -> dict[str, int]:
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
                       ) AS blocked_requests
                FROM audit_logs
                """
            ).fetchone()
    except sqlite3.Error as exc:
        raise HTTPException(status_code=500, detail="Unable to read audit statistics") from exc
    return {"total_requests": stats[0], "blocked_requests": stats[1]}


@app.get("/api/logs")
def get_logs() -> list[dict]:
    return load_audit_logs()


@app.get("/api/stats")
def get_stats() -> dict[str, int]:
    return load_audit_stats()