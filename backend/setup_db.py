import os
import sqlite3
from pathlib import Path


DATABASE_PATH = Path(
    os.getenv("DATABASE_PATH", Path(__file__).resolve().with_name("enterprise.db"))
)


def create_tables(connection: sqlite3.Connection) -> None:
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS employees (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            department TEXT NOT NULL,
            clearance_level INTEGER NOT NULL
        );

        CREATE TABLE IF NOT EXISTS secure_documents (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            required_clearance INTEGER NOT NULL
        );
        """
    )


def initialize_audit_logs(connection: sqlite3.Connection) -> None:
    connection.execute("PRAGMA journal_mode=WAL;")
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            client_id TEXT,
            tool_name TEXT,
            raw_input TEXT,
            sanitized_input TEXT,
            status TEXT,
            reason TEXT,
            execution_time_ms INTEGER
        );

        CREATE INDEX IF NOT EXISTS idx_audit_logs_timestamp ON audit_logs (timestamp DESC);
        CREATE INDEX IF NOT EXISTS idx_audit_logs_status ON audit_logs (status);
        """
    )
    columns = {
        row[1] for row in connection.execute("PRAGMA table_info(audit_logs)")
    }
    if "reason" not in columns:
        connection.execute("ALTER TABLE audit_logs ADD COLUMN reason TEXT")

    connection.execute(
        """
        UPDATE audit_logs
        SET reason = CASE
                WHEN LOWER(status) LIKE 'blocked: %'
                  OR LOWER(status) LIKE 'rejected: %'
                  OR LOWER(status) LIKE 'accepted: %'
                THEN TRIM(SUBSTR(status, INSTR(status, ':') + 1))
                WHEN LOWER(status) LIKE '%403 forbidden%'
                  OR LOWER(status) LIKE 'rate limit%'
                THEN status
                ELSE reason
            END,
            status = CASE
                WHEN LOWER(status) LIKE '%blocked%'
                  OR LOWER(status) LIKE '%rejected%'
                  OR LOWER(status) LIKE '%rate limit%'
                  OR LOWER(status) LIKE '%403 forbidden%'
                THEN 'blocked'
                ELSE 'allowed'
            END
        WHERE status NOT IN ('allowed', 'blocked')
        """
    )

def seed_database(connection: sqlite3.Connection) -> None:
    employees = [
        (1, "Alice Johnson", "Engineering", 4),
        (2, "Ben Carter", "Finance", 3),
        (3, "Carla Gomez", "Security", 5),
        (4, "David Lee", "Human Resources", 2),
        (5, "Emma Wilson", "Operations", 3),
    ]
    documents = [
        (1, "Incident Response Plan", "Procedures for responding to security incidents.", 3),
        (2, "Quarterly Financial Forecast", "Confidential projections for the next quarter.", 4),
        (3, "Executive Strategy Brief", "Strategic priorities for the executive leadership team.", 5),
        (4, "Employee Onboarding Guide", "Internal guidance for new employee onboarding.", 2),
        (5, "Operations Resilience Report", "Assessment of operational continuity measures.", 3),
    ]

    connection.execute("DELETE FROM secure_documents")
    connection.execute("DELETE FROM employees")
    connection.executemany(
        "INSERT INTO employees (id, name, department, clearance_level) VALUES (?, ?, ?, ?)",
        employees,
    )
    connection.executemany(
        "INSERT INTO secure_documents (id, title, content, required_clearance) VALUES (?, ?, ?, ?)",
        documents,
    )
    connection.commit()


def setup_database() -> None:
    with sqlite3.connect(DATABASE_PATH) as connection:
        create_tables(connection)
        initialize_audit_logs(connection)
        seed_database(connection)


if __name__ == "__main__":
    setup_database()