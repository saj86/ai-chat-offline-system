# 🪟 نصب روی Windows 10 / 11 / Server

تمام دستورات را در **PowerShell (Administrator)** اجرا کنید.

---

## مرحله ۱ — Python

```
۱. https://python.org/downloads را باز کنید
۲. Python 3.11.x (64-bit) دانلود کنید
۳. نصب با تیک زدن:
   ✅ Add Python to PATH
   ✅ Install pip
۴. تأیید:
```
```powershell
python --version    # باید 3.11.x نشان دهد
pip --version
```

---

## مرحله ۲ — Ollama روی Windows

```
۱. https://ollama.com/download/windows
۲. OllamaSetup.exe دانلود و نصب کنید
۳. بعد از نصب، Ollama خودکار در Background اجرا می‌شود
```
```powershell
ollama --version
ollama list
```

---

## مرحله ۳ — دانلود مدل‌ها

```powershell
# 8GB RAM:
ollama pull qwen2.5:3b

# 16GB RAM (پیشنهادی):
ollama pull qwen2.5:7b-instruct-q4_K_M

# 32GB RAM:
ollama pull qwen2.5:14b-instruct-q4_K_M

# همیشه لازم:
ollama pull nomic-embed-text

# اختیاری (تشخیص تصویر):
ollama pull llava:7b

ollama list
```

---

## مرحله ۴ — Visual C++ Build Tools

بعضی پکیج‌ها نیاز به کامپایلر دارند:
```
۱. https://visualstudio.microsoft.com/visual-cpp-build-tools
۲. دانلود و نصب
۳. در installer: "Desktop development with C++" را تیک بزنید
```

---

## مرحله ۵ — ODBC Driver (برای SQL Server)

```
۱. https://docs.microsoft.com/sql/connect/odbc/download-odbc-driver-for-sql-server
۲. ODBC Driver 17 for SQL Server (x64) دانلود کنید
۳. نصب معمولی
۴. تأیید:
```
```powershell
Get-OdbcDriver | Where-Object {$_.Name -like "*SQL*"}
```

---

## مرحله ۶ — ساخت محیط Python

```powershell
# ساخت پوشه
New-Item -ItemType Directory -Path "C:\ai-chat" -Force
cd C:\ai-chat

# کپی فایل‌های پروژه
# Extract کردن zip به C:\ai-chat

# ساخت محیط مجازی
python -m venv venv
.\venv\Scripts\Activate.ps1

# بروزرسانی pip
python -m pip install --upgrade pip
```

---

## مرحله ۷ — نصب کتابخانه‌ها

```powershell
cd C:\ai-chat
.\venv\Scripts\Activate.ps1

# FastAPI و backend
pip install fastapi==0.109.0 uvicorn[standard]==0.27.0 `
    sqlalchemy==2.0.25 python-multipart==0.0.7 `
    python-dotenv==1.0.0 `
    "python-jose[cryptography]==3.3.0" `
    "passlib[bcrypt]==1.7.4" `
    httpx==0.26.0 ldap3==2.9.1

# AI
pip install langchain==0.1.4 langchain-community==0.0.16 `
    langchain-ollama==0.0.2 `
    chromadb==0.4.22

# فایل‌ها
pip install PyMuPDF==1.23.26 python-docx==1.1.0 `
    openpyxl==3.1.2 pandas==2.2.0 numpy==1.26.3

# گزارش
pip install reportlab==4.1.0 matplotlib==3.8.2 apscheduler==3.10.4

# دیتابیس‌ها
pip install psycopg2-binary==2.9.9 pymysql==1.1.0 pymongo==4.6.1 pyodbc==5.0.1
```

---

## مرحله ۸ — تنظیم .env

```powershell
cd C:\ai-chat\backend
Copy-Item .env.example .env
notepad .env
```

در notepad محتوا را ویرایش کنید:
```ini
LLM_MODEL=qwen2.5:7b-instruct-q4_K_M
EMBED_MODEL=nomic-embed-text
OLLAMA_BASE_URL=http://localhost:11434
CPU_ONLY=true
NUM_THREADS=8
DB_URL=sqlite:///./ai_chat.db
DB_WORKORDER=mssql+pyodbc://sa:PASS@IP:1433/DB?driver=ODBC+Driver+17+for+SQL+Server
SECRET_KEY=your-strong-secret-key-here-min-32-chars
CHROMA_PATH=C:/ai-chat/chroma_data
```

---

## مرحله ۹ — آموزش نالج

```powershell
cd C:\ai-chat
.\venv\Scripts\Activate.ps1

# کپی PDF ها
Copy-Item "C:\path\to\manuals\*.pdf" "knowledge\farsi_pdfs\"

# آموزش
python -c "
import sys; sys.path.insert(0, 'ai-setup')
from rag_engine import KnowledgeBase
import os
kb = KnowledgeBase()
for f,t in [('knowledge/farsi_pdfs','farsi'),('knowledge/business','business'),('knowledge/technical','technical')]:
    if os.path.exists(f) and os.listdir(f):
        kb.add_folder(f, tag=t); print(f'OK: {f}')
print(f'Total: {kb.count()}')
"
```

---

## مرحله ۱۰ — اجرا

```powershell
cd C:\ai-chat\backend
..\venv\Scripts\Activate.ps1

# ساخت جداول
python seed.py

# اجرا
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

---

## مرحله ۱۱ — اجرای خودکار با Windows Service

```powershell
# نصب NSSM (Non-Sucking Service Manager)
# دانلود از https://nssm.cc/download
# Extract و در PATH قرار دهید

# ساخت service
nssm install ai-chat "C:\ai-chat\venv\Scripts\uvicorn.exe"
nssm set ai-chat AppParameters "main:app --host 0.0.0.0 --port 8000"
nssm set ai-chat AppDirectory "C:\ai-chat\backend"
nssm set ai-chat AppEnvironmentExtra "PYTHONPATH=C:\ai-chat\ai-setup"
nssm start ai-chat

# بررسی
nssm status ai-chat
```

---

## مرحله ۱۲ — بکاپ خودکار Windows

```powershell
# ساخت اسکریپت PowerShell بکاپ
New-Item -Path "C:\ai-chat\scripts\backup.ps1" -ItemType File -Value @'
$date = Get-Date -Format "yyyyMMdd_HHmm"
$dest = "C:\backup\ai-chat-$date"
New-Item -ItemType Directory -Path $dest -Force
Copy-Item "C:\ai-chat\chroma_data" $dest -Recurse
Copy-Item "C:\ai-chat\knowledge" $dest -Recurse
Copy-Item "C:\ai-chat\backend\ai_chat.db" $dest
Copy-Item "C:\ai-chat\backend\.env" "$dest\.env.backup"
Compress-Archive -Path $dest -DestinationPath "$dest.zip"
Remove-Item $dest -Recurse
Write-Host "Backup done: $dest.zip"
'@

# زمان‌بندی با Task Scheduler
$action = New-ScheduledTaskAction -Execute "PowerShell.exe" `
    -Argument "-File C:\ai-chat\scripts\backup.ps1"
$trigger = New-ScheduledTaskTrigger -Daily -At 2am
Register-ScheduledTask -TaskName "AI-Chat-Backup" `
    -Action $action -Trigger $trigger -RunLevel Highest
```

---

## ✅ تست نهایی

```powershell
# در PowerShell جدید
Invoke-RestMethod http://localhost:8000/api/health
# باید نشان دهد: @{status=ok; version=1.0}

# UI را در مرورگر باز کنید:
Start-Process "http://localhost:8000"
```
