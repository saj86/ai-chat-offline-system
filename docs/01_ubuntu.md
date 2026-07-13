# 🐧 نصب روی Ubuntu 20.04 / 22.04

## پیش از شروع — بررسی سیستم
```bash
# نسخه سیستم‌عامل
lsb_release -a

# RAM موجود
free -h

# CPU تعداد هسته
nproc

# فضای دیسک (حداقل 20GB لازم)
df -h /
```

---

## مرحله ۱ — بروزرسانی و پیش‌نیازها

```bash
sudo apt-get update && sudo apt-get upgrade -y

sudo apt-get install -y \
    curl wget git unzip nano \
    python3 python3-pip python3-venv \
    build-essential gcc g++ \
    libssl-dev libffi-dev \
    software-properties-common \
    ca-certificates gnupg

echo "✅ پیش‌نیازها نصب شدند"
python3 --version
pip3 --version
```

---

## مرحله ۲ — نصب Ollama

```bash
curl -fsSL https://ollama.com/install.sh | sh

# بررسی
ollama --version

# اجرای سرویس
sudo systemctl enable ollama
sudo systemctl start ollama
sleep 5

# تست
curl http://localhost:11434/api/tags
```

**اگه پشت پروکسی هستید:**
```bash
sudo mkdir -p /etc/systemd/system/ollama.service.d
sudo tee /etc/systemd/system/ollama.service.d/proxy.conf << CONF
[Service]
Environment="HTTP_PROXY=http://proxy:port"
Environment="HTTPS_PROXY=http://proxy:port"
CONF
sudo systemctl daemon-reload
sudo systemctl restart ollama
```

---

## مرحله ۳ — دانلود مدل AI

```bash
# بر اساس RAM انتخاب کنید — فقط یکی:

# 8GB RAM:
ollama pull qwen2.5:3b

# 16GB RAM (پیشنهادی):
ollama pull qwen2.5:7b-instruct-q4_K_M

# 32GB RAM:
ollama pull qwen2.5:14b-instruct-q4_K_M

# مدل Embedding — همیشه لازم است:
ollama pull nomic-embed-text

# مدل تشخیص تصویر — اختیاری:
ollama pull llava:7b

# بررسی
ollama list
```

---

## مرحله ۴ — ساخت محیط Python

```bash
# ساخت پوشه پروژه
sudo mkdir -p /opt/ai-chat
sudo chown $USER:$USER /opt/ai-chat
cd /opt/ai-chat

# کپی فایل‌های پروژه
cp -r /path/to/ai-chat-offline-system/* .

# ساخت محیط مجازی
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
echo "✅ محیط Python آماده: $(python --version)"
```

---

## مرحله ۵ — نصب کتابخانه‌های Python

```bash
cd /opt/ai-chat
source venv/bin/activate

# نصب کتابخانه‌های اصلی
pip install \
    fastapi==0.109.0 \
    uvicorn[standard]==0.27.0 \
    sqlalchemy==2.0.25 \
    alembic==1.13.1 \
    python-multipart==0.0.7 \
    python-dotenv==1.0.0 \
    python-jose[cryptography]==3.3.0 \
    passlib[bcrypt]==1.7.4 \
    httpx==0.26.0 \
    ldap3==2.9.1

echo "✅ FastAPI نصب شد"

# هوش مصنوعی
pip install \
    langchain==0.1.4 \
    langchain-community==0.0.16 \
    langchain-ollama==0.0.2 \
    chromadb==0.4.22 \
    sentence-transformers==2.3.1

echo "✅ LangChain و ChromaDB نصب شدند"

# پردازش فایل
pip install \
    PyMuPDF==1.23.26 \
    python-docx==1.1.0 \
    openpyxl==3.1.2 \
    pandas==2.2.0 \
    numpy==1.26.3

echo "✅ پردازش فایل نصب شد"

# گزارش و نمودار
pip install \
    reportlab==4.1.0 \
    matplotlib==3.8.2 \
    apscheduler==3.10.4

echo "✅ گزارش‌ساز نصب شد"
```

---

## مرحله ۶ — نصب درایورهای دیتابیس

```bash
source /opt/ai-chat/venv/bin/activate

# PostgreSQL
pip install psycopg2-binary==2.9.9
echo "✅ PostgreSQL"

# MySQL
pip install pymysql==1.1.0
echo "✅ MySQL"

# MongoDB
pip install pymongo==4.6.1
echo "✅ MongoDB"

# SQLite — built-in، نیازی به نصب نیست

# ── SQL Server ──
curl https://packages.microsoft.com/keys/microsoft.asc | sudo apt-key add -
curl https://packages.microsoft.com/config/ubuntu/$(lsb_release -rs)/prod.list \
    | sudo tee /etc/apt/sources.list.d/mssql-release.list
sudo apt-get update
sudo ACCEPT_EULA=Y apt-get install -y msodbcsql17 unixodbc-dev
pip install pyodbc==5.0.1
echo "✅ SQL Server"

# ── Oracle ──
# ابتدا Instant Client را از oracle.com دانلود کنید
# سپس:
# sudo apt-get install -y libaio1
# sudo mkdir /opt/oracle
# sudo unzip instantclient-basic-linux.x64-*.zip -d /opt/oracle/
# echo /opt/oracle/instantclient_21_13 | sudo tee /etc/ld.so.conf.d/oracle.conf
# sudo ldconfig
# echo 'export LD_LIBRARY_PATH=/opt/oracle/instantclient_21_13:$LD_LIBRARY_PATH' >> ~/.bashrc
# source ~/.bashrc
# pip install cx_Oracle==8.3.0
# echo "✅ Oracle"
```

---

## مرحله ۷ — تنظیم .env

```bash
cd /opt/ai-chat/backend
cp .env.example .env
nano .env
```

**محتوای .env (پر کنید):**
```ini
# ── مدل AI ──
# 8GB:  qwen2.5:3b
# 16GB: qwen2.5:7b-instruct-q4_K_M
# 32GB: qwen2.5:14b-instruct-q4_K_M
LLM_MODEL=qwen2.5:7b-instruct-q4_K_M
EMBED_MODEL=nomic-embed-text
OLLAMA_BASE_URL=http://localhost:11434

# ── CPU/GPU ──
CPU_ONLY=true
NUM_THREADS=8

# ── دیتابیس سیستم (کاربران) ──
DB_URL=sqlite:///./ai_chat.db

# ── دیتابیس‌های سازمانی شما ──
DB_WORKORDER=mssql+pyodbc://sa:PASS@IP:1433/DB?driver=ODBC+Driver+17+for+SQL+Server
DB_WAREHOUSE=postgresql://USER:PASS@IP:5432/DB
DB_PRODUCTION=oracle+cx_oracle://USER:PASS@IP:1521/SID

# ── امنیت ──
SECRET_KEY=min-32-character-random-string-here
ACCESS_TOKEN_EXPIRE_MINUTES=60

# ── مسیرها ──
CHROMA_PATH=/opt/ai-chat/chroma_data

# ── ایمیل هشدار ──
SMTP_HOST=smtp.company.local
SMTP_PORT=25
ALERT_FROM=ai-chat@company.local
ALERT_EMAILS=manager@company.com
```

---

## مرحله ۸ — آموزش نالج

```bash
cd /opt/ai-chat
source venv/bin/activate

# کپی فایل‌های PDF و Word شما
cp /path/to/manuals/*.pdf knowledge/farsi_pdfs/
cp /path/to/rules/*.md knowledge/business/

# اجرای آموزش
python3 << 'PYEOF'
import sys
sys.path.insert(0, '/opt/ai-chat/ai-setup')
from rag_engine import KnowledgeBase
import os, time

kb = KnowledgeBase()
folders = {
    'knowledge/technical':       'technical',
    'knowledge/business':        'business',
    'knowledge/procedures':      'sop',
    'knowledge/farsi_pdfs':      'farsi',
    'knowledge/sql_examples':    'sql',
    'knowledge/tribal_knowledge':'tribal',
}
for folder, tag in folders.items():
    if os.path.exists(folder) and os.listdir(folder):
        start = time.time()
        n = kb.add_folder(folder, tag=tag)
        print(f"✅ {folder}: {n} تکه ({time.time()-start:.1f}s)")
    else:
        print(f"⏭  {folder}: خالی — رد شد")

print(f"\n📚 مجموع: {kb.count()} تکه دانش آموزش دید")
PYEOF
```

---

## مرحله ۹ — اجرا

```bash
cd /opt/ai-chat/backend
source ../venv/bin/activate

# ساخت جداول و کاربران اولیه
python3 seed.py

# اجرای سرور
uvicorn main:app --host 0.0.0.0 --port 8000

# پنجره دیگر — تست
curl http://localhost:8000/api/health
```

---

## مرحله ۱۰ — سرویس systemd

```bash
sudo tee /etc/systemd/system/ai-chat.service << 'SVCEOF'
[Unit]
Description=AI Chat Offline System
After=network.target ollama.service
Requires=ollama.service

[Service]
Type=simple
User=ubuntu
Group=ubuntu
WorkingDirectory=/opt/ai-chat/backend
Environment="PATH=/opt/ai-chat/venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin"
Environment="PYTHONPATH=/opt/ai-chat/ai-setup:/opt/ai-chat/creative-features"
ExecStart=/opt/ai-chat/venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000 --workers 2
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
SVCEOF

sudo systemctl daemon-reload
sudo systemctl enable ai-chat
sudo systemctl start ai-chat
sudo systemctl status ai-chat
```

---

## مرحله ۱۱ — بکاپ خودکار

```bash
chmod +x /opt/ai-chat/scripts/backup.sh

# تست
bash /opt/ai-chat/scripts/backup.sh

# زمان‌بندی: هر شب ساعت ۲
(crontab -l 2>/dev/null; echo "0 2 * * * /opt/ai-chat/scripts/backup.sh >> /var/log/ai-chat-backup.log 2>&1") | crontab -

crontab -l
```

---

## ✅ چک‌لیست نهایی Ubuntu

```bash
echo "=== تست کامل ==="
curl -s http://localhost:8000/api/health && echo " ✅ API OK"
ollama list | grep -q "qwen2.5" && echo "✅ مدل OK" || echo "❌ مدل"
systemctl is-active --quiet ai-chat && echo "✅ سرویس OK" || echo "❌ سرویس"
systemctl is-active --quiet ollama && echo "✅ Ollama OK" || echo "❌ Ollama"
```
