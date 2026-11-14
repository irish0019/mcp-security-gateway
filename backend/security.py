import json
import threading
import time
from collections import deque
from pathlib import Path
import re
from typing import Deque


AUDIT_LOG_PATH = Path(__file__).resolve().with_name("audit_log.json")
_audit_lock = threading.Lock()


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
    status: str,
    log_path: str | Path = AUDIT_LOG_PATH,
) -> None:
    """Append one request record to a local JSON audit log."""
    record = {
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "client_id": client_id,
        "tool_name": tool_name,
        "status": status,
    }

    path = Path(log_path)
    with _audit_lock:
        records = []
        if path.exists():
            try:
                with path.open("r", encoding="utf-8") as audit_file:
                    existing = json.load(audit_file)
                if isinstance(existing, list):
                    records = existing
            except (json.JSONDecodeError, OSError):
                records = []

        records.append(record)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = path.with_suffix(path.suffix + ".tmp")
        with temporary_path.open("w", encoding="utf-8") as audit_file:
            json.dump(records, audit_file, indent=2)
        temporary_path.replace(path)