FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY admin_api.py mcp_server.py security.py setup_db.py ./

EXPOSE 8000
