from contextlib import asynccontextmanager, closing
from datetime import datetime, timedelta, timezone
import os
import sqlite3
from pathlib import Path

import jwt
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from pwdlib import PasswordHash

from setup_db import initialize_audit_logs


DATABASE_PATH = Path(
    os.getenv("DATABASE_PATH", Path(__file__).resolve().with_name("enterprise.db"))
)
load_dotenv(dotenv_path=Path(__file__).resolve().with_name(".env"))


def _required_environment_variable(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} must be set in backend/.env")
    return value


JWT_SECRET = _required_environment_variable("JWT_SECRET")
ADMIN_USERNAME = _required_environment_variable("ADMIN_USERNAME")


class LoginRequest(BaseModel):
    username: str
    password: str


@asynccontextmanager
async def lifespan(application: FastAPI):
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        initialize_audit_logs(connection)
        connection.commit()
    application.state.password_hasher = PasswordHash.recommended()
    application.state.admin_password_hash = application.state.password_hasher.hash(
        _required_environment_variable("ADMIN_PASSWORD")
    )
    yield


app = FastAPI(title="Enterprise Admin API", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


bearer_scheme = HTTPBearer(auto_error=False)


def require_valid_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> None:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        jwt.decode(
            credentials.credentials,
            JWT_SECRET,
            algorithms=["HS256"],
            options={"require": ["exp"]},
        )
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


@app.post("/api/login")
def login(credentials: LoginRequest, request: Request) -> dict[str, str]:
    if (
        credentials.username != ADMIN_USERNAME
        or not request.app.state.password_hasher.verify(
            credentials.password,
            request.app.state.admin_password_hash,
        )
    ):
        raise HTTPException(status_code=401, detail="Invalid username or password")

    access_token = jwt.encode(
        {
            "sub": ADMIN_USERNAME,
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
        },
        JWT_SECRET,
        algorithm="HS256",
    )
    return {"access_token": access_token, "token_type": "bearer"}


def load_audit_logs() -> list[dict]:
    try:
        with closing(sqlite3.connect(DATABASE_PATH)) as connection:
            connection.row_factory = sqlite3.Row
            logs = connection.execute(
                """
                SELECT timestamp, client_id, tool_name, raw_input, sanitized_input,
                       status, reason, execution_time_ms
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
                               WHEN status = 'blocked'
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
def get_logs(_: None = Depends(require_valid_token)) -> list[dict]:
    return load_audit_logs()


@app.get("/api/stats")
def get_stats(_: None = Depends(require_valid_token)) -> dict[str, int | str | None]:
    return load_audit_stats()
