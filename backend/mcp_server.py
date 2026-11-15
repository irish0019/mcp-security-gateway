import os
import sqlite3
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from security import MCPRateLimiter, authorize_client, log_request, sanitize_input


DATABASE_PATH = Path(__file__).resolve().with_name("enterprise.db")
mcp = FastMCP("Enterprise MCP Server")
rate_limiters: dict[str, MCPRateLimiter] = {}


def _prepare_request(
    client_id: str, tool_name: str, *inputs: str
) -> tuple[str, tuple[str, ...]] | str:
    clean_client_id = sanitize_input(client_id).strip()
    raw_input = ", ".join(inputs)
    if not clean_client_id:
        status = "rejected: invalid client_id"
        log_request(clean_client_id or "unknown", tool_name, raw_input, "", status, 0)
        return status

    limiter = rate_limiters.setdefault(clean_client_id, MCPRateLimiter(clean_client_id))
    if not limiter.allow_request():
        status = "rejected: rate limit exceeded"
        log_request(clean_client_id, tool_name, raw_input, "", status, 0)
        return status

    cleaned_inputs = tuple(sanitize_input(value).strip() for value in inputs)
    if any(value != original.strip() for value, original in zip(cleaned_inputs, inputs)):
        status = "accepted: input sanitized"
    else:
        status = "allowed"

    log_request(
        clean_client_id,
        tool_name,
        raw_input,
        ", ".join(cleaned_inputs),
        status,
        0,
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
        log_request(client_id, tool_name, department, "", status, 0)
        return status

    prepared = _prepare_request(client_id, "get_employee_directory", department)
    if isinstance(prepared, str):
        return prepared

    _, (department,) = prepared
    with sqlite3.connect(DATABASE_PATH) as connection:
        if department:
            rows = connection.execute(
                """
                SELECT id, name, department, clearance_level
                FROM employees
                WHERE department LIKE ?
                ORDER BY id
                """,
                (f"%{department}%",),
            ).fetchall()
        else:
            rows = connection.execute(
                """
                SELECT id, name, department, clearance_level
                FROM employees
                ORDER BY id
                """
            ).fetchall()

    return _format_rows(("id", "name", "department", "clearance_level"), rows)


@mcp.tool()
def query_secure_document(document_id: int, employee_id: int) -> str:
    """Return a document only when the employee has sufficient clearance."""
    client_id = os.environ.get("MCP_CLIENT_ID", "unknown_client")
    tool_name = "query_secure_document"
    if not authorize_client(client_id, tool_name):
        raw_input = f"document_id={document_id}, employee_id={employee_id}"
        status = (
            f"403 Forbidden: Client {client_id} is not authorized "
            f"to access {tool_name}."
        )
        log_request(client_id, tool_name, raw_input, "", status, 0)
        return status

    prepared = _prepare_request(
        client_id,
        tool_name,
        f"document_id={document_id}",
        f"employee_id={employee_id}",
    )
    if isinstance(prepared, str):
        return prepared

    clean_client_id, sanitized_inputs = prepared
    raw_input = f"document_id={document_id}, employee_id={employee_id}"
    sanitized_input = ", ".join(sanitized_inputs)
    with sqlite3.connect(DATABASE_PATH) as connection:
        employee = connection.execute(
            "SELECT clearance_level FROM employees WHERE id = ?",
            (employee_id,),
        ).fetchone()
        if employee is None:
            log_request(
                clean_client_id,
                "query_secure_document",
                raw_input,
                sanitized_input,
                "rejected: employee not found",
                0,
            )
            return "Employee not found."

        document = connection.execute(
            "SELECT title, content, required_clearance FROM secure_documents WHERE id = ?",
            (document_id,),
        ).fetchone()
        if document is None:
            log_request(
                clean_client_id,
                "query_secure_document",
                raw_input,
                sanitized_input,
                "rejected: document not found",
                0,
            )
            return "Document not found."

        title, content, required_clearance = document
        if employee[0] < required_clearance:
            log_request(
                clean_client_id,
                "query_secure_document",
                raw_input,
                sanitized_input,
                "rejected: insufficient clearance",
                0,
            )
            return "Insufficient clearance."

        log_request(
            clean_client_id,
            "query_secure_document",
            raw_input,
            sanitized_input,
            "allowed: document returned",
            0,
        )

    return _format_rows(("title", "content", "required_clearance"), [document])


if __name__ == "__main__":
    mcp.run(transport="stdio")