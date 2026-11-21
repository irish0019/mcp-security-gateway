from contextlib import closing
import os
import sqlite3
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from security import MCPRateLimiter, authorize_client, log_request, sanitize_input
from setup_db import initialize_audit_logs


DATABASE_PATH = Path(__file__).resolve().with_name("enterprise.db")
mcp = FastMCP("Enterprise MCP Server")
rate_limiters: dict[str, MCPRateLimiter] = {}


def _prepare_request(
    client_id: str, tool_name: str, *inputs: str
) -> tuple[str, tuple[str, ...]] | str:
    clean_client_id = sanitize_input(client_id).strip()
    raw_input = ", ".join(inputs)
    if not clean_client_id:
        message = "invalid client_id"
        log_request(
            clean_client_id or "unknown",
            tool_name,
            raw_input,
            "",
            "blocked",
            0,
            message,
        )
        return f"rejected: {message}"

    limiter = rate_limiters.setdefault(clean_client_id, MCPRateLimiter(clean_client_id))
    if not limiter.allow_request():
        message = "rate limit exceeded"
        log_request(
            clean_client_id, tool_name, raw_input, "", "blocked", 0, message
        )
        return f"rejected: {message}"

    cleaned_inputs = tuple(sanitize_input(value).strip() for value in inputs)
    was_sanitized = any(
        value != original.strip() for value, original in zip(cleaned_inputs, inputs)
    )

    log_request(
        clean_client_id,
        tool_name,
        raw_input,
        ", ".join(cleaned_inputs),
        "allowed",
        0,
        "input sanitized" if was_sanitized else None,
    )
    return clean_client_id, cleaned_inputs


def _format_rows(columns: tuple[str, ...], rows: list[tuple]) -> str:
    if not rows:
        return "No results found."

    formatted = [" | ".join(columns)]
    formatted.append("-" * 40)
    formatted.extend(" | ".join("" if value is None else str(value) for value in row) for row in rows)
    return "\n".join(formatted)


@mcp.tool()
def get_employee_directory(department: str = "") -> str:
    """List employees, optionally filtered by sanitized department name."""
    client_id = os.environ.get("MCP_CLIENT_ID", "unknown_client")
    tool_name = "get_employee_directory"
    if not authorize_client(client_id, tool_name):
        status = (
            f"403 Forbidden: Client {client_id} is not authorized "
            f"to access {tool_name}."
        )
        log_request(
            client_id,
            tool_name,
            department,
            "",
            "blocked",
            0,
            f"Client {client_id} is not authorized to access {tool_name}.",
        )
        return status

    prepared = _prepare_request(client_id, "get_employee_directory", department)
    if isinstance(prepared, str):
        return prepared

    _, (department,) = prepared
    with sqlite3.connect(DATABASE_PATH) as connection:
        if client_id == "admin_client":
            columns = ("id", "name", "department", "clearance_level")
            select_columns = "id, name, department, clearance_level"
        else:
            columns = ("name", "department")
            select_columns = "name, department"

        if department:
            rows = connection.execute(
                f"""
                SELECT {select_columns}
                FROM employees
                WHERE department LIKE ?
                """,
                (f"%{department}%",),
            ).fetchall()
        else:
            rows = connection.execute(
                f"""
                SELECT {select_columns}
                FROM employees
                """
            ).fetchall()

    return _format_rows(columns, rows)


@mcp.tool()
def query_secure_document(title: str) -> str:
    """Search documents by title, returning only those within client clearance."""
    client_id = os.environ.get("MCP_CLIENT_ID", "unknown_client")
    tool_name = "query_secure_document"
    if not authorize_client(client_id, tool_name):
        raw_input = title
        status = (
            f"403 Forbidden: Client {client_id} is not authorized "
            f"to access {tool_name}."
        )
        log_request(
            client_id,
            tool_name,
            raw_input,
            "",
            "blocked",
            0,
            f"Client {client_id} is not authorized to access {tool_name}.",
        )
        return status

    prepared = _prepare_request(client_id, tool_name, title)
    if isinstance(prepared, str):
        return prepared

    raw_input = title
    clean_client_id, (title,) = prepared
    sanitized_input = title
    clearance_level = {
        "admin_client": 5,
        "guest_client": 2,
    }.get(client_id, 1)
    with sqlite3.connect(DATABASE_PATH) as connection:
        documents = connection.execute(
            """
            SELECT title, content, required_clearance
            FROM secure_documents
            WHERE LOWER(title) LIKE LOWER(?)
            """,
            (f"%{title}%",),
        ).fetchall()
        if not documents:
            log_request(
                clean_client_id,
                tool_name,
                raw_input,
                sanitized_input,
                "blocked",
                0,
                "document not found",
            )
            return "Document not found."

        accessible_documents = [
            document for document in documents if clearance_level >= document[2]
        ]
        if not accessible_documents:
            log_request(
                clean_client_id,
                tool_name,
                raw_input,
                sanitized_input,
                "blocked",
                0,
                "insufficient clearance",
            )
            return "Insufficient clearance."

        log_request(
            clean_client_id,
            tool_name,
            raw_input,
            sanitized_input,
            "allowed",
            0,
        )

    return _format_rows(
        ("title", "content", "required_clearance"), accessible_documents
    )


if __name__ == "__main__":
    with closing(sqlite3.connect(DATABASE_PATH)) as connection:
        initialize_audit_logs(connection)
        connection.commit()
    mcp.run(transport="stdio")