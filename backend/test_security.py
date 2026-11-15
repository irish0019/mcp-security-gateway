from contextlib import closing
import sqlite3

import security
from setup_db import initialize_audit_logs
from security import MCPRateLimiter, authorize_client, sanitize_input


def test_sanitize_input_neutralizes_drop_table_attempt():
    malicious_input = "SELECT * FROM users; DROP TABLE users;--"

    sanitized = sanitize_input(malicious_input)

    assert "DROP TABLE" not in sanitized.upper()
    assert ";" not in sanitized
    assert "--" not in sanitized


def test_rate_limiter_allows_five_requests_and_blocks_sixth():
    limiter = MCPRateLimiter("test-client")

    allowed_results = [limiter.allow_request() for _ in range(5)]
    sixth_request_allowed = limiter.allow_request()

    assert allowed_results == [True, True, True, True, True]
    assert sixth_request_allowed is False


def test_authorize_client_checks_configured_tool_permissions():
    assert authorize_client("admin_client", "get_employee_directory") is True
    assert authorize_client("admin_client", "query_secure_document") is True
    assert authorize_client("guest_client", "get_employee_directory") is True
    assert authorize_client("guest_client", "query_secure_document") is False
    assert authorize_client("unknown_client", "get_employee_directory") is False


def test_log_request_inserts_audit_record_and_closes_connection(tmp_path, monkeypatch):
    database_path = tmp_path / "enterprise.db"
    with closing(sqlite3.connect(database_path)) as connection:
        initialize_audit_logs(connection)

    original_connect = sqlite3.connect
    opened_connections = []

    def track_connection(*args, **kwargs):
        connection = original_connect(*args, **kwargs)
        opened_connections.append(connection)
        return connection

    monkeypatch.setattr(security, "DATABASE_PATH", database_path)
    monkeypatch.setattr(security.sqlite3, "connect", track_connection)
    security.log_request(
        "test-client",
        "test-tool",
        "SELECT * FROM employees",
        "SELECT * FROM employees",
        "allowed",
        12,
    )

    with closing(original_connect(database_path)) as connection:
        row = connection.execute(
            """
            SELECT client_id, tool_name, raw_input, sanitized_input, status,
                   execution_time_ms
            FROM audit_logs
            """
        ).fetchone()

    assert row == (
        "test-client",
        "test-tool",
        "SELECT * FROM employees",
        "SELECT * FROM employees",
        "allowed",
        12,
    )
    try:
        opened_connections[0].execute("SELECT 1")
    except sqlite3.ProgrammingError:
        pass
    else:
        raise AssertionError("log_request left the database connection open")