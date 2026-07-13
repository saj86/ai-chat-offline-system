# 🍎 نصب روی macOS (Monterey / Ventura / Sonoma)

---

## مرحله ۱ — Homebrew

```bash
# اگه ندارید:
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"

# برای Mac M1/M2/M3 (Apple Silicon):
echo 'eval "$(/opt/homebrew/bin/brew shellenv)"' >> ~/.zshrc
source ~/.zshrc

brew --version
```

---

## مرحله ۲ — Python و ابزارها

```bash
brew install python@3.11 git wget
echo 'export PATH="/opt/homebrew/opt/python@3.11/bin:$PATH"' >> ~/.zshrc
source ~/.zshrc

python3.11 --version
pip3.11 --version
```

---

## مرحله ۳ — Ollama روی Mac

```bash
# گزینه ۱: دانلود مستقیم
# https://ollama.com/download/mac را باز کنید
# Ollama.dmg دانلود و نصب کنید

# گزینه ۲: با brew
brew install ollama

# شروع سرویس
brew services start ollama
# یا:
ollama serve &
sleep 3

ollama --version
```

---

## مرحله ۴ — دانلود مدل‌ها

```bash
# 8GB RAM (Unified Memory در Mac):
ollama pull qwen2.5:3b

# 16GB:
ollama pull qwen2.5:7b-instruct-q4_K_M

# 32GB (MacBook Pro M3 Pro/Max):
ollama pull qwen2.5:14b-instruct-q4_K_M

# همیشه لازم:
ollama pull nomic-embed-text

ollama list
```

> **نکته Mac M1/M2/M3:** مدل‌ها از Unified Memory استفاده می‌کنند.
> Mac M3 Pro با 36GB RAM → `qwen2.5:32b-q4` هم کار می‌کند!

---

## مرحله ۵ — محیط Python

```bash
mkdir -p ~/ai-chat
cd ~/ai-chat
cp -r /path/to/ai-chat-offline-system/* .

python3.11 -m venv venv
source venv/bin/activate
pip install --upgrade pip
```

---

## مرحله ۶ — کتابخانه‌ها

```bash
source ~/ai-chat/venv/bin/activate

# برخی پکیج‌ها روی Mac Silicon متفاوت نصب می‌شوند
export ARCHFLAGS="-arch arm64"  # برای M1/M2/M3

pip install fastapi uvicorn[standard] sqlalchemy \
    python-multipart python-dotenv \
    "python-jose[cryptography]" "passlib[bcrypt]" \
    httpx ldap3

pip install langchain langchain-community langchain-ollama chromadb

pip install PyMuPDF python-docx openpyxl pandas numpy
pip install reportlab matplotlib apscheduler

# دیتابیس‌ها
pip install psycopg2-binary pymysql pymongo

# SQL Server (ODBC) روی Mac:
brew install unixodbc
# سپس ODBC Driver از Microsoft برای macOS نصب کنید:
# https://docs.microsoft.com/sql/connect/odbc/linux-mac/install-microsoft-odbc-driver-sql-server-macos
pip install pyodbc
```

---

## مرحله ۷ — تنظیم .env

```bash
cd ~/ai-chat/backend
cp .env.example .env
nano .env   # یا: open -e .env
```

```ini
LLM_MODEL=qwen2.5:7b-instruct-q4_K_M
EMBED_MODEL=nomic-embed-text
OLLAMA_BASE_URL=http://localhost:11434
CPU_ONLY=false
NUM_THREADS=8
DB_URL=sqlite:///./ai_chat.db
SECRET_KEY=your-secret-key-here
CHROMA_PATH=/Users/YOUR_USERNAME/ai-chat/chroma_data
```

---

## مرحله ۸ — آموزش و اجرا

```bash
cd ~/ai-chat
source venv/bin/activate

# آموزش نالج
python3 -c "
import sys; sys.path.insert(0,'ai-setup')
from rag_engine import KnowledgeBase
kb = KnowledgeBase()
import os
for f,t in [('knowledge/farsi_pdfs','farsi'),('knowledge/business','business')]:
    if os.path.exists(f) and os.listdir(f):
        kb.add_folder(f, tag=t)
print(f'Total: {kb.count()}')
"

# اجرا
cd backend
python seed.py
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

---

## مرحله ۹ — LaunchAgent (اجرای خودکار در Mac)

```bash
mkdir -p ~/Library/LaunchAgents
cat > ~/Library/LaunchAgents/com.ai-chat.plist << 'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.ai-chat</string>
    <key>ProgramArguments</key>
    <array>
        <string>/Users/YOUR_USERNAME/ai-chat/venv/bin/uvicorn</string>
        <string>main:app</string>
        <string>--host</string><string>0.0.0.0</string>
        <string>--port</string><string>8000</string>
    </array>
    <key>WorkingDirectory</key>
    <string>/Users/YOUR_USERNAME/ai-chat/backend</string>
    <key>EnvironmentVariables</key>
    <dict>
        <key>PYTHONPATH</key>
        <string>/Users/YOUR_USERNAME/ai-chat/ai-setup</string>
    </dict>
    <key>RunAtLoad</key>
    <true/>
    <key>KeepAlive</key>
    <true/>
    <key>StandardOutPath</key>
    <string>/tmp/ai-chat.log</string>
    <key>StandardErrorPath</key>
    <string>/tmp/ai-chat-err.log</string>
</dict>
</plist>
PLIST

# جایگزینی نام کاربر
sed -i '' "s/YOUR_USERNAME/$USER/g" ~/Library/LaunchAgents/com.ai-chat.plist

# فعال‌سازی
launchctl load ~/Library/LaunchAgents/com.ai-chat.plist
launchctl start com.ai-chat
```

---

## ✅ تست

```bash
curl http://localhost:8000/api/health
open http://localhost:8000
```
