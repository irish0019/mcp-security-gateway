from inspect import signature

import mcp_server


def test_unauthorized_client_requests_are_logged_and_rejected(monkeypatch):
    log_entries = []
    monkeypatch.setenv("MCP_CLIENT_ID", "unknown_client")
    monkeypatch.setattr(mcp_server, "log_request", lambda *entry: log_entries.append(entry))

    directory_result = mcp_server.get_employee_directory("Engineering")
    monkeypatch.setenv("MCP_CLIENT_ID", "guest_client")
    document_result = mcp_server.query_secure_document(1, 1)

    assert "client_id" not in signature(mcp_server.get_employee_directory).parameters
    assert "client_id" not in signature(mcp_server.query_secure_document).parameters
    assert directory_result == (
        "403 Forbidden: Client unknown_client is not authorized "
        "to access get_employee_directory."
    )
    assert document_result == (
        "403 Forbidden: Client guest_client is not authorized "
        "to access query_secure_document."
    )
    assert log_entries == [
        (
            "unknown_client",
            "get_employee_directory",
            "Engineering",
            "",
            directory_result,
            0,
        ),
        (
            "guest_client",
            "query_secure_document",
            "document_id=1, employee_id=1",
            "",
            document_result,
            0,
        ),
    ]
