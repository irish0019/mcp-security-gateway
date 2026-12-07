import os
import sqlite3
import threading
import time
from collections import deque
from pathlib import Path
import re
from typing import Deque


DATABASE_PATH = Path(
    os.getenv("DATABASE_PATH", Path(__file__).resolve().with_name("enterprise.db"))
)
CLIENT_PERMISSIONS: dict[str, list[str]] = {
    "admin_client": ["get_employee_directory", "query_secure_document"],
    "analyst_client": ["get_employee_directory", "query_secure_document"],
    "guest_client": ["get_employee_directory"],
}
CLIENT_CLEARANCE: dict[str, int] = {
    "admin_client": 5,
    "analyst_client": 3,
    "guest_client": 2,
}


def get_client_clearance(client_id: str) -> int:
    return CLIENT_CLEARANCE.get(client_id, 1)


def authorize_client(client_id: str, tool_name: str) -> bool:
    return tool_name in CLIENT_PERMISSIONS.get(client_id, [])


def sanitize_input(query: str) -> str:
    """Remove common SQL injection characters and bound the input length."""
    if not isinstance(query, str):
        raise TypeError("query must be a string")

    sanitized = query.translate(
        str.maketrans("", "", "'\"`;")
    )
    sanitized = sanitized.replace("--", "").replace("/*", "").replace("*/", "")
    sanitized = re.sub(
        r"\b(DROP\s+(?:TABLE|DATABASE)|TRUNCATE\s+TABLE|DELETE\s+FROM|"
        r"INSERT\s+INTO|UPDATE\s+\w+|ALTER\s+TABLE)\b",
        "",
        sanitized,
        flags=re.IGNORECASE,
    )
    sanitized = re.sub(r"\s+", " ", sanitized).strip()
    return sanitized[:200]


class MCPRateLimiter:
    def __init__(self, client_id: str, max_requests: int = 5, window_seconds: float = 60.0):
        if not isinstance(client_id, str) or not client_id:
            raise ValueError("client_id must be a non-empty string")
        if max_requests <= 0 or window_seconds <= 0:
            raise ValueError("max_requests and window_seconds must be positive")

        self.client_id = client_id
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._timestamps: Deque[float] = deque()
        self._lock = threading.Lock()

    def allow_request(self) -> bool:
        now = time.monotonic()
        cutoff = now - self.window_seconds

        with self._lock:
            while self._timestamps and self._timestamps[0] <= cutoff:
                self._timestamps.popleft()

            if len(self._timestamps) >= self.max_requests:
                return False

            self._timestamps.append(now)
            return True

    def is_allowed(self) -> bool:
        return self.allow_request()


def log_request(
    client_id: str,
    tool_name: str,
    raw_input: str,
    sanitized_input: str,
    status: str,
    execution_time_ms: int,
    reason: str | None = None,
) -> None:
    """Insert one request record into the SQLite audit log."""
    connection = sqlite3.connect(DATABASE_PATH)
    try:
        connection.execute(
            """
            INSERT INTO audit_logs (
                client_id,
                tool_name,
                raw_input,
                sanitized_input,
                status,
                reason,
                execution_time_ms
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                client_id,
                tool_name,
                raw_input,
                sanitized_input,
                status,
                reason,
                execution_time_ms,
            ),
        )
        connection.commit()
    finally:
        connection.close()