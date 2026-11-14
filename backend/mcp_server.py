import sqlite3
from pathlib import Path

from mcp.server.fastmcp import FastMCP

from security import MCPRateLimiter, log_request, sanitize_input


DATABASE_PATH = Path(__file__).resolve().with_name("enterprise.db")
mcp = FastMCP("Enterprise MCP Server")
rate_limiters: dict[str, MCPRateLimiter] = {}


def _prepare_request(
    client_id: str, tool_name: str, *inputs: str
) -> tuple[str, tuple[str, ...]] | str:
    clean_client_id = sanitize_input(client_id).strip()
    if not clean_client_id:
        status = "rejected: invalid client_id"
        log_request(clean_client_id or "unknown", tool_name, status)
        return status

    limiter = rate_limiters.setdefault(clean_client_id, MCPRateLimiter(clean_client_id))
    if not limiter.allow_request():
        status = "rejected: rate limit exceeded"
        log_request(clean_client_id, tool_name, status)
        return status

    cleaned_inputs = tuple(sanitize_input(value).strip() for value in inputs)
    if any(value != original.strip() for value, original in zip(cleaned_inputs, inputs)):
        status = "accepted: input sanitized"
    else:
        status = "allowed"

    log_request(clean_client_id, tool_name, status)
    return clean_client_id, cleaned_inputs


def _format_rows(columns: tuple[str, ...], rows: list[tuple]) -> str:
    if not rows:
        return "No results found."

    formatted = [" | ".join(columns)]
    formatted.append("-" * 40)
    formatted.extend(" | ".join("" if value is None else str(value) for value in row) for row in rows)
    return "\n".join(formatted)


@mcp.tool()
def get_employee_directory(client_id: str, department: str = "") -> str:
    """List employees, optionally filtered by sanitized department name."""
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
def query_secure_document(client_id: str, document_id: int, employee_id: int) -> str:
    """Return a document only when the employee has sufficient clearance."""
    prepared = _prepare_request(client_id, "query_secure_document")
    if isinstance(prepared, str):
        return prepared

    with sqlite3.connect(DATABASE_PATH) as connection:
        employee = connection.execute(
            "SELECT clearance_level FROM employees WHERE id = ?",
            (employee_id,),
        ).fetchone()
        if employee is None:
            clean_client_id, _ = prepared
            log_request(clean_client_id, "query_secure_document", "rejected: employee not found")
            return "Employee not found."

        document = connection.execute(
            "SELECT title, content, required_clearance FROM secure_documents WHERE id = ?",
            (document_id,),
        ).fetchone()
        if document is None:
            clean_client_id, _ = prepared
            log_request(clean_client_id, "query_secure_document", "rejected: document not found")
            return "Document not found."

        title, content, required_clearance = document
        if employee[0] < required_clearance:
            clean_client_id, _ = prepared
            log_request(clean_client_id, "query_secure_document", "rejected: insufficient clearance")
            return "Insufficient clearance."

        clean_client_id, _ = prepared
        log_request(clean_client_id, "query_secure_document", "allowed: document returned")

    return _format_rows(("title", "content", "required_clearance"), [document])


if __name__ == "__main__":
    mcp.run(transport="stdio")