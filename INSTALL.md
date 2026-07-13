# 📥 راهنمای نصب کامل — قدم به قدم
# دستیار هوشمند داده | نسخه آفلاین

---

## فهرست روش‌های نصب

| روش | مناسب برای | زمان نصب |
|---|---|---|
| [Linux Ubuntu/Debian](#linux-ubuntu) | سرور اصلی | ~۲۰ دقیقه |
| [Linux CentOS/RHEL](#linux-centos) | سرور سازمانی | ~۲۵ دقیقه |
| [Windows 10/11](#windows) | لپتاپ/دسکتاپ | ~۳۰ دقیقه |
| [macOS](#macos) | توسعه‌دهنده | ~۱۵ دقیقه |
| [Docker](#docker) | هر سیستم‌عامل | ~۱۰ دقیقه |
| [Docker Compose](#docker-compose) | تیم/production | ~۱۰ دقیقه |

---

<a name="linux-ubuntu"></a>
## 🐧 Linux — Ubuntu 20.04 / 22.04 / Debian

### پیش‌نیازها
```bash
# بررسی نسخه سیستم‌عامل
lsb_release -a

# بروزرسانی پکیج‌ها
sudo apt-get update && sudo apt-get upgrade -y

# نصب ابزارهای پایه
sudo apt-get install -y curl wget git python3 python3-pip python3-venv \
    build-essential unzip software-properties-common
```

### قدم ۱ — نصب Ollama
```bash
# دانلود و نصب خودکار
curl -fsSL https://ollama.com/install.sh | sh

# بررسی نصب
ollama --version

# راه‌اندازی سرویس
sudo systemctl enable ollama
sudo systemctl start ollama
sleep 3

# تست
ollama list
```

### قدم ۲ — دانلود مدل‌های AI
```bash
# مدل اصلی (انتخاب بر اساس RAM)
# 8GB RAM:
ollama pull qwen2.5:3b

# 16GB RAM (پیشنهادی):
ollama pull qwen2.5:7b-instruct-q4_K_M

# 32GB RAM:
ollama pull qwen2.5:14b-instruct-q4_K_M

# مدل Embedding (همیشه نیاز است):
ollama pull nomic-embed-text

# مدل تشخیص تصویر (اختیاری — برای تشخیص عیب از عکس):
ollama pull llava:7b

# بررسی مدل‌های دانلود‌شده
ollama list
```

### قدم ۳ — نصب Python و کتابخانه‌ها
```bash
# ساخت محیط مجازی
cd /app/ai-chat-offline-system
python3 -m venv venv
source venv/bin/activate

# ارتقاء pip
pip install --upgrade pip

# نصب کتابخانه‌های اصلی
pip install fastapi uvicorn sqlalchemy \
    langchain langchain-community langchain-ollama \
    chromadb sentence-transformers \
    python-jose[cryptography] passlib[bcrypt] \
    python-multipart python-dotenv \
    PyMuPDF python-docx openpyxl \
    pandas numpy httpx ldap3 \
    apscheduler reportlab matplotlib

# نصب درایورهای دیتابیس (فقط آنچه نیاز دارید)
pip install psycopg2-binary          # PostgreSQL
pip install pymysql                   # MySQL
pip install pymongo                   # MongoDB
# SQL Server و Oracle جداگانه — بخش بعد

# نصب ویژگی‌های اضافه (اختیاری)
pip install openai-whisper            # پرسش صوتی
pip install piper-tts 2>/dev/null || true  # صدای فارسی

echo "✅ نصب کتابخانه‌ها کامل شد"
```

### قدم ۴ — نصب درایور SQL Server (اگه نیاز دارید)
```bash
# اضافه کردن Microsoft repo
curl https://packages.microsoft.com/keys/microsoft.asc | sudo apt-key add -
curl https://packages.microsoft.com/config/ubuntu/$(lsb_release -rs)/prod.list \
    | sudo tee /etc/apt/sources.list.d/mssql-release.list

sudo apt-get update
sudo ACCEPT_EULA=Y apt-get install -y msodbcsql17 unixodbc-dev

# نصب پکیج Python
pip install pyodbc

# تست
python3 -c "import pyodbc; print(pyodbc.drivers())"
```

### قدم ۵ — نصب Oracle Instant Client (اگه نیاز دارید)
```bash
# دانلود از oracle.com/database/technologies/instant-client
# (نیاز به حساب Oracle دارد)

# یا با apt (Ubuntu):
sudo apt-get install -y libaio1
mkdir -p /opt/oracle
# فایل instantclient-basic-linux.x64-*.zip را از Oracle دانلود کنید
unzip instantclient-basic-linux.x64-*.zip -d /opt/oracle/
sudo sh -c "echo /opt/oracle/instantclient_21_x > /etc/ld.so.conf.d/oracle.conf"
sudo ldconfig

pip install cx_Oracle

# تنظیم متغیر محیطی
echo 'export LD_LIBRARY_PATH=/opt/oracle/instantclient_21_x:$LD_LIBRARY_PATH' >> ~/.bashrc
source ~/.bashrc
```

### قدم ۶ — تنظیم فایل .env
```bash
cd /app/ai-chat-offline-system/backend
cp .env.example .env
nano .env
```

محتوای .env را با اطلاعات خود پر کنید:
```bash
# مدل AI (بر اساس RAM انتخاب کنید)
LLM_MODEL=qwen2.5:7b-instruct-q4_K_M
EMBED_MODEL=nomic-embed-text
OLLAMA_BASE_URL=http://localhost:11434

# تنظیمات CPU (اگه GPU ندارید)
CPU_ONLY=true
NUM_THREADS=8

# دیتابیس اصلی سیستم (کاربران و دسترسی‌ها)
DB_URL=sqlite:///./ai_chat.db

# دیتابیس‌های سازمانی شما
DB_WORKORDER=mssql+pyodbc://sa:pass@192.168.1.10:1433/erp?driver=ODBC+Driver+17+for+SQL+Server
DB_WAREHOUSE=postgresql://user:pass@192.168.1.11:5432/wms
DB_PRODUCTION=oracle+cx_oracle://user:pass@192.168.1.12:1521/MESDB

# امنیت
SECRET_KEY=your-very-secret-key-change-this-now
ACCESS_TOKEN_EXPIRE_MINUTES=60

# مسیر ChromaDB
CHROMA_PATH=./chroma_data

# ایمیل هشدار (اختیاری)
SMTP_HOST=smtp.company.local
ALERT_EMAILS=manager@company.com
```

### قدم ۷ — آموزش نالج
```bash
# کپی فایل‌های PDF و Word شما
cp /path/to/manuals/*.pdf knowledge/farsi_pdfs/
cp /path/to/procedures/*.docx knowledge/procedures/

# اجرای آموزش
cd /app/ai-chat-offline-system
source venv/bin/activate
python3 -c "
from ai_setup.rag_engine import KnowledgeBase
kb = KnowledgeBase()
kb.add_folder('knowledge/technical',  tag='technical')
kb.add_folder('knowledge/business',   tag='business')
kb.add_folder('knowledge/procedures', tag='sop')
kb.add_folder('knowledge/farsi_pdfs', tag='farsi')
print(f'✅ {kb.count()} تکه دانش یاد گرفته شد')
"
```

### قدم ۸ — ساخت داده اولیه و اجرا
```bash
cd /app/ai-chat-offline-system/backend
source ../venv/bin/activate

# ساخت جداول و کاربران پیش‌فرض
python3 seed.py

# اجرای سرور
uvicorn main:app --host 0.0.0.0 --port 8000 --reload

# یا برای production:
uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2
```

### قدم ۹ — تنظیم سرویس systemd (برای اجرای خودکار)
```bash
sudo nano /etc/systemd/system/ai-chat.service
```

```ini
[Unit]
Description=AI Chat Offline System
After=network.target ollama.service

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/app/ai-chat-offline-system/backend
Environment="PATH=/app/ai-chat-offline-system/venv/bin"
ExecStart=/app/ai-chat-offline-system/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable ai-chat
sudo systemctl start ai-chat
sudo systemctl status ai-chat
```

### قدم ۱۰ — تنظیم بکاپ خودکار
```bash
chmod +x /app/ai-chat-offline-system/scripts/backup.sh

# تنظیم cron برای بکاپ شبانه ساعت ۲
(crontab -l 2>/dev/null; echo "0 2 * * * /app/ai-chat-offline-system/scripts/backup.sh >> /var/log/ai-chat-backup.log 2>&1") | crontab -

# تست بکاپ
bash /app/ai-chat-offline-system/scripts/backup.sh
```

### تست نهایی
```bash
# Health check
curl http://localhost:8000/api/health

# UI را در مرورگر باز کنید:
# http://your-server-ip:8000
# یا فایل ui/dashboard.html را مستقیم باز کنید
```

---

<a name="linux-centos"></a>
## 🎩 Linux — CentOS 7/8 / RHEL / Rocky Linux

### قدم ۱ — پیش‌نیازها
```bash
sudo yum update -y
sudo yum install -y curl wget git python3 python3-pip \
    gcc gcc-c++ make unzip epel-release

# CentOS 8 / Rocky:
sudo dnf install -y python3 python3-pip gcc gcc-c++ make
```

### قدم ۲ — نصب Ollama
```bash
curl -fsSL https://ollama.com/install.sh | sh
sudo systemctl enable ollama && sudo systemctl start ollama
```

### قدم ۳ — محیط Python
```bash
python3 -m venv /app/venv
source /app/venv/bin/activate
pip install --upgrade pip
pip install fastapi uvicorn sqlalchemy langchain langchain-community \
    langchain-ollama chromadb python-jose passlib python-multipart \
    python-dotenv PyMuPDF python-docx openpyxl pandas numpy httpx
```

### قدم ۴ — SQL Server روی CentOS
```bash
sudo curl -o /etc/yum.repos.d/mssql-release.repo \
    https://packages.microsoft.com/config/rhel/8/prod.repo
sudo ACCEPT_EULA=Y yum install -y msodbcsql17 unixODBC-devel
pip install pyodbc
```

### قدم ۵ — ادامه مثل Ubuntu (قدم ۶ به بعد)

---

<a name="windows"></a>
## 🪟 Windows 10 / 11

### قدم ۱ — نصب Python
```
۱. به https://python.org بروید
۲. دانلود Python 3.11 (Windows installer 64-bit)
۳. نصب با تیک زدن "Add Python to PATH"
۴. بررسی: python --version
```

### قدم ۲ — نصب Ollama
```
۱. به https://ollama.com/download/windows بروید
۲. فایل OllamaSetup.exe را دانلود کنید
۳. نصب معمولی
۴. بررسی در PowerShell: ollama --version
```

### قدم ۳ — دانلود مدل‌ها (PowerShell)
```powershell
# PowerShell را به عنوان Administrator باز کنید
ollama pull qwen2.5:7b-instruct-q4_K_M
ollama pull nomic-embed-text
ollama pull llava:7b
```

### قدم ۴ — نصب ODBC Driver برای SQL Server
```
۱. به https://docs.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server بروید
۲. دانلود ODBC Driver 17 for SQL Server
۳. نصب معمولی
```

### قدم ۵ — نصب Visual C++ Build Tools (برای بعضی پکیج‌ها)
```
۱. به https://visualstudio.microsoft.com/visual-cpp-build-tools بروید
۲. دانلود و نصب
۳. انتخاب "C++ build tools"
```

### قدم ۶ — نصب کتابخانه‌ها (PowerShell)
```powershell
cd C:\ai-chat-offline-system

# ساخت محیط مجازی
python -m venv venv
.\venv\Scripts\Activate.ps1

# نصب
pip install fastapi uvicorn sqlalchemy langchain langchain-community `
    langchain-ollama chromadb python-jose passlib python-multipart `
    python-dotenv PyMuPDF python-docx openpyxl pandas numpy httpx `
    pyodbc pymysql psycopg2-binary pymongo
```

### قدم ۷ — تنظیم .env
```powershell
# در پوشه backend
copy .env.example .env
notepad .env
```

### قدم ۸ — اجرا (PowerShell)
```powershell
cd C:\ai-chat-offline-system\backend
..\venv\Scripts\Activate.ps1
python seed.py
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

### قدم ۹ — اجرای خودکار با Task Scheduler
```powershell
# ساخت فایل bat
New-Item -Path "C:\ai-chat-offline-system\start.bat" -ItemType File -Value @"
@echo off
cd C:\ai-chat-offline-system\backend
C:\ai-chat-offline-system\venv\Scripts\uvicorn.exe main:app --host 0.0.0.0 --port 8000
"@

# یا از Task Scheduler → Create Task استفاده کنید
```

---

<a name="macos"></a>
## 🍎 macOS (Monterey / Ventura / Sonoma)

### قدم ۱ — نصب Homebrew (اگه ندارید)
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
```

### قدم ۲ — نصب پیش‌نیازها
```bash
brew install python@3.11 git wget
echo 'export PATH="/opt/homebrew/opt/python@3.11/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc
```

### قدم ۳ — نصب Ollama
```bash
# دانلود از https://ollama.com/download/mac
# یا با brew:
brew install ollama

# شروع سرویس
ollama serve &
sleep 2

ollama pull qwen2.5:7b-instruct-q4_K_M
ollama pull nomic-embed-text
```

### قدم ۴ — نصب کتابخانه‌ها
```bash
cd /path/to/ai-chat-offline-system
python3 -m venv venv
source venv/bin/activate
pip install fastapi uvicorn sqlalchemy langchain langchain-community \
    langchain-ollama chromadb python-jose passlib python-multipart \
    python-dotenv PyMuPDF python-docx openpyxl pandas numpy httpx \
    pymysql psycopg2-binary pymongo
```

### قدم ۵ — اجرا
```bash
cd backend
source ../venv/bin/activate
python seed.py
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

---

<a name="docker"></a>
## 🐳 Docker — تک‌کانتینر

### پیش‌نیاز: نصب Docker
```bash
# Linux:
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
newgrp docker

# Windows/Mac: Docker Desktop را از docker.com/products/docker-desktop نصب کنید
```

### Dockerfile
```dockerfile
# ذخیره این فایل به عنوان Dockerfile در ریشه پروژه
FROM python:3.11-slim

# نصب ابزارهای سیستمی
RUN apt-get update && apt-get install -y \
    curl wget git unzip \
    build-essential gcc \
    unixodbc-dev \
    && rm -rf /var/lib/apt/lists/*

# نصب Ollama
RUN curl -fsSL https://ollama.com/install.sh | sh

# تنظیم پوشه کار
WORKDIR /app

# کپی کتابخانه‌ها
COPY backend/requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install langchain-ollama chromadb PyMuPDF python-docx openpyxl

# کپی فایل‌های پروژه
COPY backend/ /app/backend/
COPY ai-setup/ /app/ai-setup/
COPY creative-features/ /app/creative-features/
COPY ui/ /app/ui/
COPY knowledge/ /app/knowledge/
COPY scripts/ /app/scripts/

# ساخت پوشه‌های لازم
RUN mkdir -p /app/chroma_data /backup

# اسکریپت شروع
RUN cat > /start.sh << 'STARTEOF'
#!/bin/bash
set -e

# شروع Ollama
ollama serve &
OLLAMA_PID=$!
echo "⏳ Ollama در حال راه‌اندازی..."
sleep 8

# دانلود مدل اگه نصب نشده
MODEL=${LLM_MODEL:-qwen2.5:7b-instruct-q4_K_M}
if ! ollama list | grep -q "$MODEL"; then
    echo "📥 دانلود مدل $MODEL..."
    ollama pull $MODEL
fi

if ! ollama list | grep -q "nomic-embed-text"; then
    echo "📥 دانلود Embedding model..."
    ollama pull nomic-embed-text
fi

echo "✅ Ollama آماده است"

# آموزش نالج اگه ChromaDB خالی است
cd /app
if [ ! -d /app/chroma_data/chroma.sqlite3 ]; then
    echo "📚 آموزش نالج اولیه..."
    python3 -c "
from ai_setup.rag_engine import KnowledgeBase
import os
kb = KnowledgeBase()
for folder in ['knowledge/technical','knowledge/business','knowledge/farsi_pdfs','knowledge/procedures']:
    if os.path.exists(folder) and os.listdir(folder):
        kb.add_folder(folder)
print(f'✅ {kb.count()} تکه دانش آموزش دید')
" 2>/dev/null || echo "⚠️ نالج بعداً اضافه کنید"
fi

# اجرای seed
cd /app/backend
python3 seed.py 2>/dev/null || true

# شروع FastAPI
echo "🚀 سرور در حال اجرا روی پورت 8000..."
exec uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1
STARTEOF
RUN chmod +x /start.sh

# پورت
EXPOSE 8000 11434

# Volume برای داده‌ها
VOLUME ["/app/chroma_data", "/app/knowledge", "/backup", "/root/.ollama"]

# نقطه شروع
CMD ["/start.sh"]
```

### ساخت و اجرا
```bash
# ساخت image
docker build -t ai-chat-offline .

# اجرا
docker run -d \
    --name ai-chat \
    -p 8000:8000 \
    -p 11434:11434 \
    -v ai_chroma:/app/chroma_data \
    -v ai_knowledge:/app/knowledge \
    -v ai_ollama:/root/.ollama \
    -v /backup:/backup \
    -e LLM_MODEL=qwen2.5:7b-instruct-q4_K_M \
    -e CPU_ONLY=true \
    -e NUM_THREADS=8 \
    -e SECRET_KEY=your-secret-key \
    -e DB_URL=sqlite:///./ai_chat.db \
    --restart unless-stopped \
    ai-chat-offline

# مشاهده لاگ‌ها
docker logs -f ai-chat

# تست
curl http://localhost:8000/api/health
```

### دستورات مفید Docker
```bash
# ورود به کانتینر
docker exec -it ai-chat bash

# اضافه کردن PDF برای آموزش
docker cp /local/path/manual.pdf ai-chat:/app/knowledge/farsi_pdfs/
docker exec ai-chat python3 -c "
from ai_setup.rag_engine import KnowledgeBase
kb = KnowledgeBase()
kb.add_folder('knowledge/farsi_pdfs', tag='farsi')
print(kb.count())
"

# بکاپ از Docker
docker exec ai-chat bash /app/scripts/backup.sh
docker cp ai-chat:/backup/ai-chat-backup-*.tar.gz ./

# ری‌استارت
docker restart ai-chat

# آپدیت (بدون از دست دادن داده)
docker pull ai-chat-offline:latest
docker stop ai-chat && docker rm ai-chat
# دوباره docker run با همان volume‌ها
```

---

<a name="docker-compose"></a>
## 🐳🐳 Docker Compose — چند سرویس

این روش برای production توصیه می‌شود — همه سرویس‌ها خودکار مدیریت می‌شوند.

### docker-compose.yml
```yaml
version: '3.8'

services:

  # ── سرویس اصلی AI Chat ──
  ai-chat:
    build: .
    container_name: ai-chat
    ports:
      - "8000:8000"
    environment:
      - LLM_MODEL=${LLM_MODEL:-qwen2.5:7b-instruct-q4_K_M}
      - EMBED_MODEL=nomic-embed-text
      - OLLAMA_BASE_URL=http://ollama:11434
      - CPU_ONLY=${CPU_ONLY:-true}
      - NUM_THREADS=${NUM_THREADS:-8}
      - SECRET_KEY=${SECRET_KEY:-change-this-secret}
      - DB_URL=postgresql://ai_user:ai_pass@postgres:5432/ai_chat_db
      - CHROMA_PATH=/app/chroma_data
      - SMTP_HOST=${SMTP_HOST:-}
      - ALERT_EMAILS=${ALERT_EMAILS:-}
      # دیتابیس‌های سازمانی
      - DB_WORKORDER=${DB_WORKORDER:-}
      - DB_WAREHOUSE=${DB_WAREHOUSE:-}
      - DB_PRODUCTION=${DB_PRODUCTION:-}
    volumes:
      - chroma_data:/app/chroma_data
      - knowledge_data:/app/knowledge
      - backup_data:/backup
    depends_on:
      postgres:
        condition: service_healthy
      ollama:
        condition: service_started
    restart: unless-stopped
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/api/health"]
      interval: 30s
      timeout: 10s
      retries: 5
      start_period: 120s

  # ── Ollama — موتور AI ──
  ollama:
    image: ollama/ollama:latest
    container_name: ollama
    ports:
      - "11434:11434"
    volumes:
      - ollama_models:/root/.ollama
    restart: unless-stopped
    # GPU support (اگه NVIDIA دارید کامنت را بردارید):
    # deploy:
    #   resources:
    #     reservations:
    #       devices:
    #         - driver: nvidia
    #           count: 1
    #           capabilities: [gpu]

  # ── PostgreSQL — دیتابیس کاربران ──
  postgres:
    image: postgres:15-alpine
    container_name: ai-chat-db
    environment:
      POSTGRES_DB: ai_chat_db
      POSTGRES_USER: ai_user
      POSTGRES_PASSWORD: ai_pass
    volumes:
      - postgres_data:/var/lib/postgresql/data
    restart: unless-stopped
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U ai_user -d ai_chat_db"]
      interval: 10s
      timeout: 5s
      retries: 5

  # ── Nginx — وب‌سرور و پروکسی ──
  nginx:
    image: nginx:alpine
    container_name: ai-chat-nginx
    ports:
      - "80:80"
      - "443:443"
    volumes:
      - ./nginx.conf:/etc/nginx/conf.d/default.conf:ro
      - ./ui:/usr/share/nginx/html:ro
      - nginx_certs:/etc/nginx/certs
    depends_on:
      - ai-chat
    restart: unless-stopped

  # ── Model Puller — دانلود مدل‌ها ──
  model-puller:
    image: ollama/ollama:latest
    container_name: model-puller
    volumes:
      - ollama_models:/root/.ollama
    environment:
      - OLLAMA_HOST=ollama:11434
    entrypoint: >
      sh -c "
        sleep 10 &&
        ollama pull ${LLM_MODEL:-qwen2.5:7b-instruct-q4_K_M} &&
        ollama pull nomic-embed-text &&
        echo '✅ مدل‌ها آماده هستند'
      "
    depends_on:
      - ollama
    restart: "no"

  # ── Backup Service — بکاپ خودکار ──
  backup:
    image: python:3.11-slim
    container_name: ai-chat-backup
    volumes:
      - chroma_data:/app/chroma_data:ro
      - knowledge_data:/app/knowledge:ro
      - postgres_data:/app/postgres_data:ro
      - backup_data:/backup
      - ./scripts:/scripts:ro
    environment:
      - PGPASSWORD=ai_pass
    entrypoint: >
      sh -c "
        pip install -q schedule &&
        python3 -c \"
import schedule, time, subprocess, datetime

def do_backup():
    ts = datetime.datetime.now().strftime('%Y%m%d_%H%M')
    print(f'[{ts}] شروع بکاپ...')
    subprocess.run(['tar','-czf',f'/backup/ai-chat-backup-{ts}.tar.gz',
                    '/app/chroma_data','/app/knowledge'], check=True)
    print(f'[{ts}] بکاپ کامل شد')

schedule.every().day.at('02:00').do(do_backup)
print('⏰ بکاپ خودکار فعال — هر شب ساعت ۲')
while True: schedule.run_pending(); time.sleep(60)
        \"
      "
    restart: unless-stopped

volumes:
  chroma_data:
  knowledge_data:
  ollama_models:
  postgres_data:
  backup_data:
  nginx_certs:
```

### فایل nginx.conf
```nginx
server {
    listen 80;
    server_name _;

    # UI
    location / {
        root /usr/share/nginx/html;
        index dashboard.html;
        try_files $uri $uri/ /dashboard.html;
    }

    # API
    location /api/ {
        proxy_pass http://ai-chat:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_read_timeout 300s;
        client_max_body_size 50M;
    }

    # WebSocket برای Digital Twin
    location /api/twin/ws/ {
        proxy_pass http://ai-chat:8000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "Upgrade";
        proxy_read_timeout 3600s;
    }

    # Static files
    location /static/ {
        proxy_pass http://ai-chat:8000;
    }
}
```

### فایل .env برای Docker Compose
```bash
# .env کنار docker-compose.yml
LLM_MODEL=qwen2.5:7b-instruct-q4_K_M
CPU_ONLY=true
NUM_THREADS=8
SECRET_KEY=your-very-strong-secret-key-min-32-chars

# دیتابیس‌های سازمانی
DB_WORKORDER=mssql+pyodbc://sa:pass@192.168.1.10:1433/erp?driver=ODBC+Driver+17+for+SQL+Server
DB_WAREHOUSE=postgresql://user:pass@192.168.1.11:5432/wms

# ایمیل هشدار
SMTP_HOST=smtp.company.local
ALERT_EMAILS=manager@company.com,cto@company.com
```

### اجرای Docker Compose
```bash
# اجرای کامل
docker-compose up -d

# مشاهده لاگ همه سرویس‌ها
docker-compose logs -f

# مشاهده وضعیت
docker-compose ps

# متوقف کردن
docker-compose down

# متوقف کردن و حذف داده‌ها (احتیاط!)
docker-compose down -v
```

### دستورات مدیریت با Docker Compose
```bash
# اضافه کردن PDF برای آموزش
docker cp /local/manual.pdf ai-chat:/app/knowledge/farsi_pdfs/
docker exec ai-chat python3 -c "
from ai_setup.rag_engine import KnowledgeBase
kb = KnowledgeBase()
kb.add_folder('knowledge/farsi_pdfs', tag='farsi')
print(f'✅ {kb.count()} تکه')
"

# بکاپ دستی
docker exec ai-chat bash /app/scripts/backup.sh
docker cp ai-chat:/backup/ai-chat-backup-$(date +%Y%m%d)*.tar.gz ./

# مشاهده لاگ یک سرویس
docker-compose logs -f ai-chat
docker-compose logs -f ollama

# ری‌استارت یک سرویس
docker-compose restart ai-chat

# آپدیت بدون از دست دادن داده
docker-compose pull
docker-compose up -d --no-deps ai-chat
```

---

## 🔍 عیب‌یابی رایج

```bash
# ۱. Ollama کار نمی‌کند
systemctl status ollama
journalctl -u ollama -n 50
curl http://localhost:11434/api/tags

# ۲. پورت ۸۰۰۰ اشغال است
lsof -i :8000
kill -9 $(lsof -t -i:8000)

# ۳. مشکل RAM — مدل کوچک‌تر بگیرید
free -h
ollama pull qwen2.5:3b

# ۴. Docker — مشکل volume
docker volume ls
docker volume inspect ai-chat-offline-system_chroma_data

# ۵. لاگ FastAPI
docker exec ai-chat cat /tmp/uvicorn.log
# یا
journalctl -u ai-chat -n 100

# ۶. تست اتصال دیتابیس
docker exec ai-chat python3 -c "
import sqlalchemy as sa
e = sa.create_engine('postgresql://ai_user:ai_pass@postgres/ai_chat_db')
with e.connect() as c: print('✅ DB OK:', c.execute(sa.text('SELECT version()')).fetchone())
"
```

---

## ✅ چک‌لیست نصب

- [ ] Python 3.10+ نصب شده
- [ ] Ollama نصب شده و در حال اجراست
- [ ] مدل LLM دانلود شده (`ollama list`)
- [ ] مدل Embedding دانلود شده
- [ ] فایل `.env` تنظیم شده
- [ ] دیتابیس‌های سازمانی در `.env` اضافه شده
- [ ] `python seed.py` اجرا شده
- [ ] PDF های نالج آموزش داده شده
- [ ] `curl http://localhost:8000/api/health` جواب `{"status":"ok"}` می‌دهد
- [ ] `ui/dashboard.html` در مرورگر باز می‌شود
- [ ] بکاپ خودکار با cron تنظیم شده
