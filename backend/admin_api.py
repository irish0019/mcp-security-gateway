import json
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware


AUDIT_LOG_PATH = Path(__file__).resolve().with_name("audit_log.json")

app = FastAPI(title="Enterprise Admin API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def load_audit_logs() -> list[dict]:
    if not AUDIT_LOG_PATH.exists():
        return []

    try:
        with AUDIT_LOG_PATH.open("r", encoding="utf-8") as audit_file:
            logs = json.load(audit_file)
    except (json.JSONDecodeError, OSError) as exc:
        raise HTTPException(status_code=500, detail="Unable to read audit log") from exc

    if not isinstance(logs, list):
        raise HTTPException(status_code=500, detail="Audit log must contain a JSON list")
    return logs


@app.get("/api/logs")
def get_logs() -> list[dict]:
    return load_audit_logs()


@app.get("/api/stats")
def get_stats() -> dict[str, int]:
    logs = load_audit_logs()
    blocked = sum(
        1
        for entry in logs
        if isinstance(entry, dict)
        and (
            "blocked" in str(entry.get("status", "")).lower()
            or "rejected" in str(entry.get("status", "")).lower()
            or "rate limit" in str(entry.get("status", "")).lower()
        )
    )
    return {
        "total_requests": len(logs),
        "blocked_requests": blocked,
    }