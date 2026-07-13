# 🐳 نصب با Docker و Docker Compose

---

## بخش الف — نصب Docker روی هر سیستم‌عامل

### Ubuntu / Debian
```bash
# حذف نسخه قدیمی
sudo apt-get remove -y docker docker-engine docker.io containerd runc 2>/dev/null

# نصب پیش‌نیازها
sudo apt-get update
sudo apt-get install -y ca-certificates curl gnupg lsb-release

# اضافه کردن GPG key
sudo mkdir -p /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg \
    | sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg

# اضافه کردن repository
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
  https://download.docker.com/linux/ubuntu $(lsb_release -cs) stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# نصب Docker
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io \
    docker-buildx-plugin docker-compose-plugin

# اجرا بدون sudo
sudo usermod -aG docker $USER
newgrp docker

# تست
docker --version
docker compose version
docker run hello-world
```

### CentOS / Rocky Linux
```bash
# نصب پیش‌نیاز
sudo yum install -y yum-utils

# اضافه کردن repository
sudo yum-config-manager \
    --add-repo https://download.docker.com/linux/centos/docker-ce.repo

# نصب
sudo yum install -y docker-ce docker-ce-cli containerd.io \
    docker-buildx-plugin docker-compose-plugin

# شروع
sudo systemctl enable docker
sudo systemctl start docker
sudo usermod -aG docker $USER
newgrp docker

docker --version
```

### Windows
```
۱. https://docs.docker.com/desktop/install/windows-install
۲. Docker Desktop for Windows دانلود کنید
۳. نصب (WSL2 backend پیشنهادی)
۴. بعد از نصب، Docker Desktop را باز کنید
۵. PowerShell: docker --version
```

### macOS
```bash
# گزینه ۱: Docker Desktop
# https://docs.docker.com/desktop/install/mac-install
# Docker.dmg دانلود و نصب کنید

# گزینه ۲: با brew
brew install --cask docker
open /Applications/Docker.app

# تست
docker --version
```

---

## بخش ب — فایل‌های Docker پروژه

### Dockerfile
```dockerfile
FROM python:3.11-slim

# متغیرهای build
ARG LLM_MODEL=qwen2.5:7b-instruct-q4_K_M

# نصب ابزارهای سیستمی
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl wget git unzip \
    gcc g++ build-essential \
    libssl-dev libffi-dev \
    unixodbc-dev \
    libaio1 \
    && rm -rf /var/lib/apt/lists/*

# نصب Ollama
RUN curl -fsSL https://ollama.com/install.sh | sh

WORKDIR /app

# نصب Python dependencies
COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r /tmp/requirements.txt && \
    pip install --no-cache-dir \
        langchain==0.1.4 \
        langchain-community==0.0.16 \
        langchain-ollama==0.0.2 \
        chromadb==0.4.22 \
        sentence-transformers==2.3.1 \
        PyMuPDF==1.23.26 \
        python-docx==1.1.0 \
        openpyxl==3.1.2 \
        pandas==2.2.0 \
        numpy==1.26.3 \
        reportlab==4.1.0 \
        matplotlib==3.8.2 \
        apscheduler==3.10.4 \
        pyodbc==5.0.1 \
        psycopg2-binary==2.9.9 \
        pymysql==1.1.0 \
        pymongo==4.6.1 \
        httpx==0.26.0 \
        ldap3==2.9.1

# کپی کدها
COPY backend/         /app/backend/
COPY ai-setup/        /app/ai-setup/
COPY creative-features/ /app/creative-features/
COPY ui/              /app/ui/
COPY knowledge/       /app/knowledge/
COPY scripts/         /app/scripts/

# ساخت پوشه‌ها
RUN mkdir -p /app/chroma_data /backup /var/log/ai-chat

# ساخت اسکریپت راه‌اندازی
COPY docker-entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

EXPOSE 8000 11434

VOLUME ["/app/chroma_data", "/app/knowledge", "/backup", "/root/.ollama"]

HEALTHCHECK --interval=30s --timeout=10s --start-period=180s --retries=5 \
    CMD curl -f http://localhost:8000/api/health || exit 1

ENTRYPOINT ["/entrypoint.sh"]
```

### docker-entrypoint.sh
```bash
#!/bin/bash
set -e

echo ""
echo "════════════════════════════════════"
echo "  🧠 دستیار هوشمند داده"
echo "  شروع راه‌اندازی..."
echo "════════════════════════════════════"

# ── شروع Ollama ──
echo "⏳ راه‌اندازی Ollama..."
ollama serve &
OLLAMA_PID=$!

# صبر برای آماده شدن Ollama
MAX_WAIT=60
COUNT=0
while ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; do
    sleep 2
    COUNT=$((COUNT+2))
    if [ $COUNT -ge $MAX_WAIT ]; then
        echo "❌ Ollama راه‌اندازی نشد"
        exit 1
    fi
done
echo "✅ Ollama آماده است"

# ── دانلود مدل‌ها اگه نصب نشده ──
LLM=${LLM_MODEL:-qwen2.5:7b-instruct-q4_K_M}
EMBED=${EMBED_MODEL:-nomic-embed-text}

if ! ollama list 2>/dev/null | grep -q "$(echo $LLM | cut -d: -f1)"; then
    echo "📥 دانلود مدل $LLM (ممکن است چند دقیقه طول بکشد)..."
    ollama pull $LLM
    echo "✅ مدل $LLM آماده است"
else
    echo "✅ مدل $LLM از قبل موجود است"
fi

if ! ollama list 2>/dev/null | grep -q "nomic-embed-text"; then
    echo "📥 دانلود مدل Embedding..."
    ollama pull $EMBED
    echo "✅ Embedding آماده است"
fi

# ── آموزش نالج اولیه ──
cd /app
CHROMA_DB="${CHROMA_PATH:-/app/chroma_data}"
if [ ! -f "$CHROMA_DB/chroma.sqlite3" ]; then
    echo "📚 آموزش نالج اولیه..."
    python3 -c "
import sys
sys.path.insert(0, '/app/ai-setup')
sys.path.insert(0, '/app/creative-features')
from rag_engine import KnowledgeBase
import os

kb = KnowledgeBase()
folders = [
    ('knowledge/technical',        'technical'),
    ('knowledge/business',         'business'),
    ('knowledge/procedures',       'sop'),
    ('knowledge/farsi_pdfs',       'farsi'),
    ('knowledge/sql_examples',     'sql'),
    ('knowledge/tribal_knowledge', 'tribal'),
]
for folder, tag in folders:
    if os.path.exists(folder) and os.listdir(folder):
        n = kb.add_folder(folder, tag=tag)
        print(f'  ✅ {folder}: {n} تکه')

total = kb.count()
print(f'📚 مجموع: {total} تکه دانش آموزش دید')
" 2>/dev/null || echo "⚠️  نالج را بعداً اضافه کنید"
else
    echo "✅ دانش‌نامه از قبل موجود است"
fi

# ── seed دیتابیس ──
cd /app/backend
echo "🗄️  راه‌اندازی دیتابیس..."
python3 seed.py 2>/dev/null && echo "✅ دیتابیس آماده" || echo "⚠️  seed قبلاً اجرا شده"

# ── شروع FastAPI ──
echo ""
echo "🚀 سرور در حال اجرا روی پورت 8000..."
echo "════════════════════════════════════"
export PYTHONPATH="/app/ai-setup:/app/creative-features:$PYTHONPATH"
exec uvicorn main:app \
    --host 0.0.0.0 \
    --port 8000 \
    --workers ${WORKERS:-1} \
    --log-level info
```

### docker-compose.yml
```yaml
version: '3.8'

services:

  # ════ سرویس اصلی AI ════
  ai-chat:
    build:
      context: .
      dockerfile: Dockerfile
      args:
        LLM_MODEL: ${LLM_MODEL:-qwen2.5:7b-instruct-q4_K_M}
    image: ai-chat-offline:latest
    container_name: ai-chat
    restart: unless-stopped
    ports:
      - "8000:8000"
    environment:
      # مدل‌های AI
      - LLM_MODEL=${LLM_MODEL:-qwen2.5:7b-instruct-q4_K_M}
      - EMBED_MODEL=${EMBED_MODEL:-nomic-embed-text}
      - OLLAMA_BASE_URL=http://localhost:11434

      # سخت‌افزار
      - CPU_ONLY=${CPU_ONLY:-true}
      - NUM_THREADS=${NUM_THREADS:-8}
      - WORKERS=${WORKERS:-1}

      # امنیت
      - SECRET_KEY=${SECRET_KEY:?SECRET_KEY must be set}
      - ACCESS_TOKEN_EXPIRE_MINUTES=${TOKEN_EXPIRE:-60}

      # دیتابیس اصلی (کاربران)
      - DB_URL=${DB_URL:-sqlite:///./ai_chat.db}

      # دیتابیس‌های سازمانی
      - DB_WORKORDER=${DB_WORKORDER:-}
      - DB_WAREHOUSE=${DB_WAREHOUSE:-}
      - DB_PRODUCTION=${DB_PRODUCTION:-}
      - DB_FINANCE=${DB_FINANCE:-}
      - DB_HR=${DB_HR:-}

      # مسیر ChromaDB
      - CHROMA_PATH=/app/chroma_data

      # ایمیل هشدار
      - SMTP_HOST=${SMTP_HOST:-}
      - SMTP_PORT=${SMTP_PORT:-25}
      - ALERT_FROM=${ALERT_FROM:-}
      - ALERT_EMAILS=${ALERT_EMAILS:-}

      # SSO خارجی
      - EXTERNAL_JWT_SECRET=${EXTERNAL_JWT_SECRET:-}
      - EXTERNAL_SESSION_VERIFY_URL=${EXTERNAL_SESSION_VERIFY_URL:-}
      - LDAP_SERVER=${LDAP_SERVER:-}
      - LDAP_DOMAIN=${LDAP_DOMAIN:-}
      - VALID_API_KEYS=${VALID_API_KEYS:-}
    volumes:
      - chroma_data:/app/chroma_data
      - knowledge_data:/app/knowledge
      - ollama_models:/root/.ollama
      - backup_data:/backup
      - ./logs:/var/log/ai-chat
    networks:
      - ai-net
    healthcheck:
      test: ["CMD", "curl", "-sf", "http://localhost:8000/api/health"]
      interval: 30s
      timeout: 15s
      retries: 10
      start_period: 180s

  # ════ Nginx — پروکسی ════
  nginx:
    image: nginx:1.25-alpine
    container_name: ai-chat-nginx
    restart: unless-stopped
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx/nginx.conf:/etc/nginx/conf.d/default.conf:ro
      - ./ui:/usr/share/nginx/html:ro
      - nginx_certs:/etc/nginx/certs
      - ./logs/nginx:/var/log/nginx
    depends_on:
      ai-chat:
        condition: service_healthy
    networks:
      - ai-net

  # ════ Watchtower — آپدیت خودکار ════
  watchtower:
    image: containrrr/watchtower
    container_name: watchtower
    restart: unless-stopped
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
    environment:
      - WATCHTOWER_SCHEDULE=0 0 3 * * *
      - WATCHTOWER_CLEANUP=true
      - WATCHTOWER_INCLUDE_STOPPED=false
    command: ai-chat
    networks:
      - ai-net

volumes:
  chroma_data:
    name: ai-chat-chroma
  knowledge_data:
    name: ai-chat-knowledge
  ollama_models:
    name: ai-chat-ollama
  backup_data:
    name: ai-chat-backup
  nginx_certs:
    name: ai-chat-certs

networks:
  ai-net:
    name: ai-chat-network
    driver: bridge
```

### nginx/nginx.conf
```nginx
server {
    listen 80;
    server_name _;
    client_max_body_size 100M;

    # UI اصلی
    location / {
        root /usr/share/nginx/html;
        index dashboard.html;
        try_files $uri $uri/ /dashboard.html;
    }

    # API
    location /api/ {
        proxy_pass http://ai-chat:8000;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_read_timeout 300s;
        proxy_connect_timeout 30s;
    }

    # WebSocket برای Digital Twin
    location /api/twin/ws/ {
        proxy_pass http://ai-chat:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "Upgrade";
        proxy_set_header Host $host;
        proxy_read_timeout 3600s;
    }

    # Static
    location /static/ {
        proxy_pass http://ai-chat:8000;
        expires 7d;
        add_header Cache-Control "public, immutable";
    }

    # Health check
    location /health {
        proxy_pass http://ai-chat:8000/api/health;
    }
}
```

### .env برای Docker Compose
```bash
# .env — کنار docker-compose.yml
# ══ مدل ══
LLM_MODEL=qwen2.5:7b-instruct-q4_K_M
EMBED_MODEL=nomic-embed-text

# ══ سخت‌افزار ══
CPU_ONLY=true
NUM_THREADS=8
WORKERS=1

# ══ امنیت (حتماً تغییر دهید) ══
SECRET_KEY=change-this-to-a-random-32-character-string

# ══ دیتابیس‌های سازمانی ══
DB_WORKORDER=mssql+pyodbc://sa:PASS@192.168.1.10:1433/ERP?driver=ODBC+Driver+17+for+SQL+Server
DB_WAREHOUSE=postgresql://user:PASS@192.168.1.11:5432/wms
DB_PRODUCTION=oracle+cx_oracle://user:PASS@192.168.1.12:1521/MESDB

# ══ ایمیل هشدار ══
SMTP_HOST=smtp.company.local
SMTP_PORT=25
ALERT_EMAILS=manager@company.com

# ══ SSO (اختیاری) ══
EXTERNAL_JWT_SECRET=
LDAP_SERVER=ldap://192.168.1.5
LDAP_DOMAIN=company.local
VALID_API_KEYS=mobile-key-abc123
```

---

## بخش ج — دستورات اجرا

### اجرای اول (همه چیز از صفر)
```bash
cd ai-chat-offline-system

# ساخت image
docker compose build

# اجرا (اولین بار مدل‌ها دانلود می‌شوند — صبر کنید)
docker compose up -d

# مشاهده پیشرفت
docker compose logs -f ai-chat
```

### بررسی وضعیت
```bash
# همه سرویس‌ها
docker compose ps

# لاگ یک سرویس
docker compose logs -f ai-chat
docker compose logs -f nginx

# health check
curl http://localhost:8000/api/health
curl http://localhost/health
```

---

## بخش د — مدیریت نالج در Docker

### اضافه کردن PDF
```bash
# روش ۱ — کپی مستقیم به volume
docker cp /local/path/manual.pdf ai-chat:/app/knowledge/farsi_pdfs/

# آموزش
docker exec ai-chat python3 -c "
import sys
sys.path.insert(0, '/app/ai-setup')
from rag_engine import KnowledgeBase
kb = KnowledgeBase()
kb.add_folder('knowledge/farsi_pdfs', tag='farsi')
print(f'✅ {kb.count()} تکه')
"

# روش ۲ — mount پوشه محلی (در docker-compose.yml)
# volumes:
#   - /local/knowledge:/app/knowledge
```

### اضافه کردن دیتابیس جدید
```bash
# ویرایش .env
nano .env
# اضافه کنید: DB_NEW=postgresql://...

# ری‌استارت
docker compose restart ai-chat

# یا بدون ری‌استارت از طریق API
TOKEN=$(curl -s -X POST http://localhost:8000/api/auth/login \
    -d "username=ali.ahmadi&password=Ali@1234" \
    | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

curl -X POST http://localhost:8000/api/admin/modules \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"id":"new_mod","label":"ماژول جدید","icon":"🆕","is_active":true}'
```

---

## بخش ه — بکاپ در Docker

### بکاپ دستی
```bash
# بکاپ از volume‌ها
docker run --rm \
    -v ai-chat-chroma:/chroma_data \
    -v ai-chat-knowledge:/knowledge \
    -v $(pwd)/backup:/backup \
    alpine:latest \
    tar -czf /backup/ai-chat-backup-$(date +%Y%m%d_%H%M).tar.gz \
    /chroma_data /knowledge

echo "✅ بکاپ در پوشه backup/"
```

### بکاپ خودکار با cron روی هاست
```bash
# اضافه کردن به crontab هاست
(crontab -l 2>/dev/null; cat << 'CRON'
0 2 * * * docker run --rm \
    -v ai-chat-chroma:/chroma_data \
    -v ai-chat-knowledge:/knowledge \
    -v /backup:/backup \
    alpine:latest \
    tar -czf /backup/ai-chat-backup-$(date +\%Y\%m\%d_\%H\%M).tar.gz \
    /chroma_data /knowledge >> /var/log/ai-chat-backup.log 2>&1
CRON
) | crontab -
```

### بازیابی بکاپ
```bash
# متوقف کردن
docker compose down

# بازیابی volume‌ها
docker run --rm \
    -v ai-chat-chroma:/chroma_data \
    -v /backup:/backup \
    alpine:latest \
    sh -c "cd / && tar -xzf /backup/ai-chat-backup-YYYYMMDD_HHMM.tar.gz"

# شروع مجدد
docker compose up -d
```

---

## بخش و — آپدیت بدون از دست دادن داده
```bash
# pull آخرین تغییرات کد
git pull  # یا دانلود zip جدید

# rebuild image
docker compose build ai-chat

# ری‌استارت فقط سرویس ai-chat (داده‌ها در volume محفوظ است)
docker compose up -d --no-deps ai-chat

# بررسی
docker compose logs -f ai-chat
curl http://localhost:8000/api/health
```

---

## بخش ز — GPU در Docker (اختیاری)

```bash
# نصب NVIDIA Container Toolkit
curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey \
    | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
curl -s -L https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list \
    | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' \
    | sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
sudo apt-get update
sudo apt-get install -y nvidia-container-toolkit
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker

# تست
docker run --rm --gpus all nvidia/cuda:11.8.0-base-ubuntu22.04 nvidia-smi
```

در `docker-compose.yml` برای استفاده از GPU:
```yaml
  ai-chat:
    ...
    environment:
      - CPU_ONLY=false
    deploy:
      resources:
        reservations:
          devices:
            - driver: nvidia
              count: 1
              capabilities: [gpu]
```

---

## ✅ چک‌لیست Docker

```bash
echo "=== تست کامل Docker ==="
docker compose ps
curl -s http://localhost:8000/api/health | python3 -m json.tool
docker exec ai-chat ollama list
docker exec ai-chat python3 -c "
import sys; sys.path.insert(0,'/app/ai-setup')
from rag_engine import KnowledgeBase
print(f'نالج: {KnowledgeBase().count()} تکه')
"
echo "✅ همه چیز OK"
```
