from contextlib import closing
import sqlite3
from datetime import datetime, timedelta

import admin_api
from fastapi.testclient import TestClient
from setup_db import initialize_audit_logs


def test_logs_return_latest_50_and_stats_use_database_counts(tmp_path, monkeypatch):
    database_path = tmp_path / "enterprise.db"
    with closing(sqlite3.connect(database_path)) as connection:
        initialize_audit_logs(connection)
        statuses = ["Blocked", "rejected: invalid client_id", "allowed", "rate limit exceeded"]
        connection.executemany(
            """
            INSERT INTO audit_logs (timestamp, client_id, tool_name, status)
            VALUES (?, ?, ?, ?)
            """,
            [
                (
                    (datetime(2026, 1, 1) + timedelta(minutes=index)).isoformat(),
                    f"client-{index}",
                    "test-tool",
                    statuses[index % len(statuses)],
                )
                for index in range(55)
            ],
        )
        connection.commit()
    monkeypatch.setattr(admin_api, "DATABASE_PATH", database_path)

    logs = admin_api.get_logs()
    stats = admin_api.get_stats()

    assert len(logs) == 50
    assert logs[0]["client_id"] == "client-54"
    assert logs[-1]["client_id"] == "client-5"
    assert stats == {
        "total_requests": 55,
        "blocked_requests": 41,
        "last_execution": (datetime(2026, 1, 1) + timedelta(minutes=54)).isoformat(),
    }


def test_api_key_is_required_for_protected_routes(tmp_path, monkeypatch):
    database_path = tmp_path / "enterprise.db"
    with closing(sqlite3.connect(database_path)) as connection:
        initialize_audit_logs(connection)
    monkeypatch.setattr(admin_api, "DATABASE_PATH", database_path)
    client = TestClient(admin_api.app)

    for path in ("/api/logs", "/api/stats"):
        assert client.get(path).status_code == 401
        assert client.get(path, headers={"x-api-key": "wrong-key"}).status_code == 401
        assert client.get(path, headers={"x-api-key": "admin_secret_2026"}).status_code == 200


def test_health_check_reports_database_status(tmp_path, monkeypatch):
    database_path = tmp_path / "enterprise.db"
    monkeypatch.setattr(admin_api, "DATABASE_PATH", database_path)
    client = TestClient(admin_api.app)

    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "database": "connected"}

    monkeypatch.setattr(admin_api, "DATABASE_PATH", tmp_path)
    assert client.get("/api/health").status_code == 503
