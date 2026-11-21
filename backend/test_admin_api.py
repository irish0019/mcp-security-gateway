from contextlib import closing
import sqlite3
from datetime import datetime, timedelta, timezone

import admin_api
import jwt
from fastapi.testclient import TestClient
from pwdlib import PasswordHash
from setup_db import initialize_audit_logs


def test_logs_return_latest_50_and_stats_use_database_counts(tmp_path, monkeypatch):
    database_path = tmp_path / "enterprise.db"
    with closing(sqlite3.connect(database_path)) as connection:
        initialize_audit_logs(connection)
        requests = [
            ("blocked", "unauthorized client"),
            ("blocked", "invalid client_id"),
            ("allowed", None),
            ("blocked", "rate limit exceeded"),
            ("blocked", "insufficient clearance"),
        ]
        connection.executemany(
            """
            INSERT INTO audit_logs (
                timestamp, client_id, tool_name, status, reason
            )
            VALUES (?, ?, ?, ?, ?)
            """,
            [
                (
                    (datetime(2026, 1, 1) + timedelta(minutes=index)).isoformat(),
                    f"client-{index}",
                    "test-tool",
                    *requests[index % len(requests)],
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
    assert logs[0]["status"] == "blocked"
    assert logs[0]["reason"] == "insufficient clearance"
    assert logs[-1]["client_id"] == "client-5"
    assert stats == {
        "total_requests": 55,
        "blocked_requests": 44,
        "last_execution": (datetime(2026, 1, 1) + timedelta(minutes=54)).isoformat(),
    }


def test_login_and_bearer_token_protect_routes(tmp_path, monkeypatch):
    database_path = tmp_path / "enterprise.db"
    with closing(sqlite3.connect(database_path)) as connection:
        initialize_audit_logs(connection)
    monkeypatch.setattr(admin_api, "DATABASE_PATH", database_path)
    monkeypatch.setattr(admin_api, "ADMIN_USERNAME", "test-admin")
    monkeypatch.setattr(admin_api, "JWT_SECRET", "test-jwt-secret-that-is-at-least-32-bytes")

    with TestClient(admin_api.app) as client:
        admin_api.app.state.admin_password_hash = PasswordHash.recommended().hash(
            "test-password"
        )

        assert client.post(
            "/api/login",
            json={"username": "wrong-admin", "password": "test-password"},
        ).status_code == 401
        assert client.post(
            "/api/login",
            json={"username": "test-admin", "password": "wrong-password"},
        ).status_code == 401

        login_response = client.post(
            "/api/login",
            json={"username": "test-admin", "password": "test-password"},
        )
        assert login_response.status_code == 200
        token_response = login_response.json()
        assert token_response["token_type"] == "bearer"
        decoded_token = jwt.decode(
            token_response["access_token"],
            "test-jwt-secret-that-is-at-least-32-bytes",
            algorithms=["HS256"],
        )
        assert decoded_token["sub"] == "test-admin"
        assert 0 < decoded_token["exp"] - datetime.now(timezone.utc).timestamp() <= 1800

        for path in ("/api/logs", "/api/stats"):
            assert client.get(path).status_code == 401
            assert client.get(path, headers={"Authorization": "Bearer invalid"}).status_code == 401
            assert client.get(
                path,
                headers={"Authorization": f"Bearer {token_response['access_token']}"},
            ).status_code == 200

        forged_token = jwt.encode(
            {"sub": "test-admin", "exp": datetime.now(timezone.utc) + timedelta(minutes=5)},
            "incorrect-secret-that-is-at-least-32-bytes",
            algorithm="HS256",
        )
        assert client.get(
            "/api/logs",
            headers={"Authorization": f"Bearer {forged_token}"},
        ).status_code == 401

        expired_token = jwt.encode(
            {
                "sub": "test-admin",
                "exp": datetime.now(timezone.utc) - timedelta(seconds=1),
            },
            "test-jwt-secret-that-is-at-least-32-bytes",
            algorithm="HS256",
        )
        assert client.get(
            "/api/logs",
            headers={"Authorization": f"Bearer {expired_token}"},
        ).status_code == 401
        token_without_expiration = jwt.encode(
            {"sub": "test-admin"},
            "test-jwt-secret-that-is-at-least-32-bytes",
            algorithm="HS256",
        )
        assert client.get(
            "/api/logs",
            headers={"Authorization": f"Bearer {token_without_expiration}"},
        ).status_code == 401


def test_health_check_reports_database_status(tmp_path, monkeypatch):
    database_path = tmp_path / "enterprise.db"
    monkeypatch.setattr(admin_api, "DATABASE_PATH", database_path)
    client = TestClient(admin_api.app)

    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy", "database": "connected"}

    monkeypatch.setattr(admin_api, "DATABASE_PATH", tmp_path)
    assert client.get("/api/health").status_code == 503
