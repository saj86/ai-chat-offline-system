FROM python:3.11-slim

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl wget git unzip gcc g++ build-essential \
    libssl-dev libffi-dev unixodbc-dev libaio1 \
    && rm -rf /var/lib/apt/lists/*

RUN curl -fsSL https://ollama.com/install.sh | sh

WORKDIR /app

RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir \
        fastapi==0.109.0 "uvicorn[standard]==0.27.0" \
        sqlalchemy==2.0.25 python-multipart==0.0.7 \
        python-dotenv==1.0.0 "python-jose[cryptography]==3.3.0" \
        "passlib[bcrypt]==1.7.4" httpx==0.26.0 ldap3==2.9.1 \
        langchain==0.1.4 langchain-community==0.0.16 \
        langchain-ollama==0.0.2 chromadb==0.4.22 \
        PyMuPDF==1.23.26 python-docx==1.1.0 \
        openpyxl==3.1.2 pandas==2.2.0 numpy==1.26.3 \
        reportlab==4.1.0 matplotlib==3.8.2 apscheduler==3.10.4 \
        pyodbc==5.0.1 psycopg2-binary==2.9.9 \
        pymysql==1.1.0 pymongo==4.6.1

COPY backend/         /app/backend/
COPY ai-setup/        /app/ai-setup/
COPY creative-features/ /app/creative-features/
COPY ui/              /app/ui/
COPY knowledge/       /app/knowledge/
COPY scripts/         /app/scripts/

RUN mkdir -p /app/chroma_data /backup /var/log/ai-chat

COPY docker-entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8000 11434
VOLUME ["/app/chroma_data", "/app/knowledge", "/backup", "/root/.ollama"]
HEALTHCHECK --interval=30s --timeout=10s --start-period=180s --retries=5 \
    CMD curl -f http://localhost:8000/api/health || exit 1
ENTRYPOINT ["/entrypoint.sh"]
