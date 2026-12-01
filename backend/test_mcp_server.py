import sqlite3
from inspect import signature

import mcp_server


def test_unauthorized_client_requests_are_logged_and_rejected(monkeypatch):
    log_entries = []
    monkeypatch.setenv("MCP_CLIENT_ID", "unknown_client")
    monkeypatch.setattr(mcp_server, "log_request", lambda *entry: log_entries.append(entry))

    directory_result = mcp_server.get_employee_directory("Engineering")
    monkeypatch.setenv("MCP_CLIENT_ID", "guest_client")
    document_result = mcp_server.query_secure_document("Incident Response")

    assert "client_id" not in signature(mcp_server.get_employee_directory).parameters
    assert tuple(signature(mcp_server.query_secure_document).parameters) == ("title",)
    assert directory_result == "403 Forbidden: Insufficient permissions."
    assert document_result == "403 Forbidden: Insufficient permissions."
    assert log_entries == [
        (
            "unknown_client",
            "get_employee_directory",
            "Engineering",
            "",
            "forbidden",
            0,
            "Client unknown_client is not authorized to access get_employee_directory.",
        ),
        (
            "guest_client",
            "query_secure_document",
            "Incident Response",
            "",
            "forbidden",
            0,
            "Client guest_client is not authorized to access query_secure_document.",
        ),
    ]


def test_short_document_query_is_blocked_and_logged(monkeypatch):
    log_entries = []
    monkeypatch.setenv("MCP_CLIENT_ID", "analyst_client")
    monkeypatch.setattr(
        mcp_server, "log_request", lambda *entry: log_entries.append(entry)
    )

    result = mcp_server.query_secure_document("  a ")

    assert result == "Invalid query: please provide at least 2 characters."
    assert log_entries == [
        (
            "analyst_client",
            "query_secure_document",
            "  a ",
            "a",
            "blocked",
            0,
            "query too short",
        )
    ]


def test_secure_document_search_is_case_insensitive_and_checks_client_clearance(
    monkeypatch,
):
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(
            """
            CREATE TABLE secure_documents (
                id INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                required_clearance INTEGER NOT NULL
            )
            """
        )
        connection.executemany(
            "INSERT INTO secure_documents VALUES (?, ?, ?, ?)",
            [
                (1, "Incident Response Plan", "Accessible content", 3),
                (2, "Restricted Incident Notes", "Restricted content", 4),
                (3, "Incident Response Appendix", "Lower-level content", 2),
            ],
        )
        monkeypatch.setattr(mcp_server, "DATABASE_PATH", ":memory:")
        monkeypatch.setattr(mcp_server.sqlite3, "connect", lambda _: connection)
        monkeypatch.setattr(mcp_server, "log_request", lambda *entry: None)
        monkeypatch.setattr(mcp_server, "rate_limiters", {})
        monkeypatch.setenv("MCP_CLIENT_ID", "analyst_client")

        result = mcp_server.query_secure_document("incident response")
        restricted_result = mcp_server.query_secure_document("restricted")

        assert "Incident Response Plan | Accessible content | 3" in result
        assert "Incident Response Appendix | Lower-level content | 2" in result
        assert "Restricted Incident Notes" not in result
        assert restricted_result == "Document not found."
    finally:
        connection.close()


def test_employee_directory_enforces_field_level_rbac(monkeypatch):
    connection = sqlite3.connect(":memory:")
    try:
        connection.execute(
            """
            CREATE TABLE employees (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                department TEXT NOT NULL,
                clearance_level INTEGER NOT NULL
            )
            """
        )
        connection.execute(
            "INSERT INTO employees VALUES (?, ?, ?, ?)",
            (1, "Alice Johnson", "Engineering", 4),
        )
        monkeypatch.setattr(mcp_server, "DATABASE_PATH", ":memory:")
        monkeypatch.setattr(mcp_server.sqlite3, "connect", lambda _: connection)
        monkeypatch.setattr(mcp_server, "log_request", lambda *entry: None)
        monkeypatch.setattr(mcp_server, "rate_limiters", {})

        monkeypatch.setenv("MCP_CLIENT_ID", "guest_client")
        guest_result = mcp_server.get_employee_directory("Engineering")

        monkeypatch.setenv("MCP_CLIENT_ID", "analyst_client")
        analyst_result = mcp_server.get_employee_directory("Engineering")

        monkeypatch.setenv("MCP_CLIENT_ID", "admin_client")
        admin_result = mcp_server.get_employee_directory("Engineering")

        assert "name | department" in guest_result
        assert "clearance_level" not in guest_result
        assert "Alice Johnson" in guest_result
        assert "name | department" in analyst_result
        assert "clearance_level" not in analyst_result
        assert "id | name | department | clearance_level" in admin_result
        assert "1 | Alice Johnson | Engineering | 4" in admin_result
    finally:
        connection.close()
