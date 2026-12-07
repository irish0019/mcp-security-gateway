# Enterprise AI Security Gateway & Observability Platform (MCP)

A zero-trust **Model Context Protocol (MCP)** security gateway and full-stack observability platform built with **Python, FastAPI, React, Tailwind CSS, and SQLite**. 

Rather than exposing internal databases directly to LLMs, this gateway enforces **3-tier Role-Based Access Control (RBAC)**, server-side clearance filtering, field-level authorization (OWASP API3 mitigation), rate limiting, and parameterized input sanitization—while streaming every allowed, blocked, and forbidden tool call into a concurrent relational audit log monitored via a JWT-secured React dashboard.

---

## Dashboard & Verification

> **Note:** Replace the placeholder paths below with your screenshots in `assets/` before pushing to GitHub.

| Admin Observability Dashboard | Automated Security Test Suite (`pytest -v`) |
| :---: | :---: |
| ![Admin Dashboard](assets/dashboard-preview.png) | ![Pytest Output](assets/pytest-results.png) |

---

## System Architecture

```text
┌────────────────────────┐          MCP (stdio)          ┌────────────────────────────────────┐
│  LLM Client            │ ────────────────────────────► │  Zero-Trust MCP Gateway            │
│  (Claude Desktop)      │ ◄──────────────────────────── │  • 3-Tier RBAC & Clearance Engine  │
│  MCP_CLIENT_ID=<role>  │   Generic 403 / Filtered Data │  • Field-Level Authorization       │
└────────────────────────┘                               │  • Rate Limiter & SQLi Sanitizer   │
                                                         └─────────────────┬──────────────────┘
                                                                           │ Concurrent Writes
                                                                           ▼
                                                         ┌────────────────────────────────────┐
                                                         │  SQLite Database (WAL Mode)        │
                                                         │  • employees & secure_documents    │
                                                         │  • indexed audit_logs telemetry    │
                                                         └─────────────────┬──────────────────┘
                                                                           │ Concurrent Reads
                                                                           ▼
┌────────────────────────┐     HTTPS / Bearer JWT        ┌────────────────────────────────────┐
│  React + Tailwind UI   │ ◄───────────────────────────► │  FastAPI Admin Microservice        │
│  • Login & Session Mgmt│                               │  • POST /api/login (PyJWT+Argon2)  │
│  • Audit Log Explorer  │                               │  • GET  /api/logs & /api/stats     │
│  • Live Health Status  │                               │  • GET  /api/health (Public SRE)   │
└────────────────────────┘                               └────────────────────────────────────┘
```

---

## Security & Engineering Highlights

### 1. 3-Tier RBAC & Server-Side Clearance Matrix
Client identity is injected via the server-side `MCP_CLIENT_ID` environment variable rather than trusting LLM-supplied parameters, eliminating identity spoofing.

| Client Role | Clearance Level | `get_employee_directory` | `query_secure_document` |
| :--- | :---: | :--- | :--- |
| **`admin_client`** | **5** | Full access (includes `clearance_level` metadata) | Access to all documents (Tiers 1–5) |
| **`analyst_client`** | **3** | Restricted fields (`name`, `department` only) | Access to Tiers 1–3 only (blocked from Tiers 4–5) |
| **`guest_client`** | **2** | Restricted fields (`name`, `department` only) | **403 Forbidden** (fail-fast rejection) |

### 2. Red-Teaming & OWASP API3 (BOPLA) Mitigation
During adversarial LLM red-teaming against the gateway, `get_employee_directory` initially returned employee `clearance_level` metadata to `guest_client`—a classic **Broken Object Property Level Authorization (OWASP API3)** exposure. This was patched with **field-level RBAC**, dynamically restricting SQL `SELECT` projections based on the authenticated role.

### 3. Defense-in-Depth Controls
* **Fail-Fast & Zero-Leakage Errors:** Unauthorized tool calls are rejected before any query logic executes and return a generic `403 Forbidden: Insufficient permissions.` string—preventing internal role or tool-name enumeration while recording full context in `audit_logs`.
* **Input Validation & SQLi Resilience:** Enforces minimum query lengths on document searches, strips malicious patterns, and uses strictly parameterized SQLite queries to neutralize tautologies (`' OR '1'='1`) and destructive payloads (`DROP TABLE`).
* **Concurrent Telemetry (WAL Mode):** SQLite runs in Write-Ahead Logging mode with indexed `audit_logs` columns so the MCP server and FastAPI dashboard can read and write concurrently without database lock contention.
* **Stateless Admin Auth:** The FastAPI management layer hashes admin credentials with **Argon2 (`pwdlib`)** and issues short-lived **HS256 JWTs (`PyJWT`)** with automatic `401` session expiration handling on the React frontend.

---

## Tech Stack

* **Backend & Security:** Python 3.12, FastAPI, Model Context Protocol (MCP), PyJWT, `pwdlib[argon2]`, `python-dotenv`
* **Database:** SQLite3 (WAL Mode, Indexed Telemetry)
* **Frontend:** React, Vite, Tailwind CSS
* **Testing:** `pytest`, `httpx` (FastAPI `TestClient`)

---

## Local Setup & Installation

### Run the dashboard with Docker
With Docker Compose installed, start the backend and dashboard with one command:
```bash
docker compose up --build
```
Open `http://localhost:5173` and sign in with `admin` / `admin`. The SQLite database is stored in a named Docker volume and initialized on first start. The default credentials and signing secret are for local development only; set `ADMIN_USERNAME`, `ADMIN_PASSWORD`, and `JWT_SECRET` in the environment before deploying, and do not expose these services publicly without configuring them.

### 1. Clone & Configure Environment
```bash
git clone https://github.com/irish0019/mcp-security-gateway.git
cd your-repo/backend
```

Create a virtual environment and install dependencies:
```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt
```

Generate a JWT signing secret and create `backend/.env` (use `.env.example` as a template):
```bash
python -c "import secrets; print(secrets.token_urlsafe(32))"
```
```env
JWT_SECRET=your_generated_secret_here
ADMIN_USERNAME=admin
ADMIN_PASSWORD=your_secure_password
```

### 2. Initialize the Database
Seed the `employees`, `secure_documents`, and `audit_logs` tables:
```bash
python setup_db.py
```

### 3. Run the FastAPI Admin Microservice
```bash
uvicorn admin_api:app --reload --port 8000
```
* Public SRE health check: `http://localhost:8000/api/health`

### 4. Run the React Observability Dashboard
In a second terminal:
```bash
cd frontend
npm install
npm run dev
```
Open the local Vite URL, sign in using the `ADMIN_USERNAME` and `ADMIN_PASSWORD` from your `.env` file, and monitor live audit telemetry.

### 5. Connect to Claude Desktop (MCP `stdio`)
Add the server to your `claude_desktop_config.json` and swap `MCP_CLIENT_ID` between `admin_client`, `analyst_client`, and `guest_client` to observe different enforcement policies:
```json
{
  "mcpServers": {
    "enterprise-security-gateway": {
      "command": "/absolute/path/to/backend/venv/bin/python",
      "args": ["/absolute/path/to/backend/mcp_server.py"],
      "env": {
        "MCP_CLIENT_ID": "analyst_client"
      }
    }
  }
}
```

---

## Running Automated Security Tests

From the `backend/` directory:
```bash
pytest -v
```

The test suite verifies:
1. **RBAC Deny & No Leakage:** `guest_client` receives a generic `403` without exposing internal role or tool names.
2. **Field-Level RBAC:** `clearance_level` is withheld from non-admin clients in directory responses.
3. **Multi-Tier Clearance:** `analyst_client` (Level 3) accesses Tier 2–3 documents but is blocked from Tier 4–5 documents.
4. **Input Validation & SQLi:** Short/empty queries are rejected; SQL injection payloads return no unauthorized data.
5. **REST API Security:** Public `/api/health` returns `200`, protected routes return `401` without a token, and `/api/login` issues a valid Bearer JWT.

---

## Scope & Known Limitations
* **Transport Layer Testing:** The current `pytest` suite unit-tests MCP tool handlers and FastAPI endpoints directly for fast feedback; end-to-end `stdio` transport integration tests are scoped as a future enhancement.
* **Single-Node Storage:** SQLite in WAL mode is ideal for local `stdio` MCP deployments. Scaling to a multi-node remote MCP (SSE/Streamable HTTP) architecture would swap SQLite for PostgreSQL and move rate-limiting state to Redis.