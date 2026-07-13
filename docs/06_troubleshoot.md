# 🔧 عیب‌یابی — رایج‌ترین مشکلات

---

## ۱. Ollama

```bash
# مشکل: ollama command not found
curl -fsSL https://ollama.com/install.sh | sh
export PATH=$PATH:/usr/local/bin
which ollama

# مشکل: سرویس کار نمی‌کند
sudo systemctl restart ollama
sudo journalctl -u ollama -n 50 --no-pager

# مشکل: مدل دانلود نمی‌شود (پشت پروکسی)
export HTTPS_PROXY=http://proxy:port
ollama pull qwen2.5:7b-instruct-q4_K_M

# مشکل: RAM کم — Out of Memory
# مدل کوچک‌تر بگیرید:
ollama pull qwen2.5:3b
# یا num_ctx کمتر بگذارید در .env:
# OLLAMA_NUM_CTX=2048

# بررسی مصرف منابع
ollama ps
```

---

## ۲. Python / pip

```bash
# مشکل: pip install خطا می‌دهد (build tools)
sudo apt-get install -y build-essential python3-dev
# یا روی Windows: Visual C++ Build Tools نصب کنید

# مشکل: chromadb نصب نمی‌شود
pip install --upgrade pip setuptools wheel
pip install chromadb --no-build-isolation

# مشکل: PyMuPDF خطا
pip install PyMuPDF==1.23.26 --no-cache-dir

# مشکل: محیط مجازی فعال نیست
source venv/bin/activate      # Linux/Mac
.\venv\Scripts\Activate.ps1   # Windows
which python  # باید /path/to/venv/bin/python باشد
```

---

## ۳. SQL Server

```bash
# بررسی نصب ODBC
odbcinst -j
odbcinst -q -d

# تست اتصال
python3 -c "
import pyodbc
conn_str = 'DRIVER={ODBC Driver 17 for SQL Server};SERVER=IP,1433;DATABASE=DB;UID=sa;PWD=PASS'
try:
    conn = pyodbc.connect(conn_str, timeout=5)
    print('✅ SQL Server متصل شد')
    conn.close()
except Exception as e:
    print(f'❌ {e}')
"

# مشکل: ODBC Driver یافت نشد روی Ubuntu
sudo ACCEPT_EULA=Y apt-get install -y msodbcsql17
# بررسی
cat /etc/odbcinst.ini
```

---

## ۴. Oracle

```bash
# مشکل: DPI-1047
echo $LD_LIBRARY_PATH
ls /opt/oracle/instantclient*/

# اضافه کردن به PATH
export LD_LIBRARY_PATH=/opt/oracle/instantclient_21_13:$LD_LIBRARY_PATH
sudo ldconfig

# تست
python3 -c "import cx_Oracle; print(cx_Oracle.version)"
```

---

## ۵. FastAPI / سرور

```bash
# مشکل: پورت 8000 اشغال است
lsof -i :8000
kill -9 $(lsof -t -i:8000)

# مشکل: Permission denied
sudo chown -R $USER:$USER /opt/ai-chat

# مشکل: seed.py خطا می‌دهد
cd backend
python3 -c "from database import create_tables; create_tables(); print('OK')"

# مشکل: import error
export PYTHONPATH=/opt/ai-chat/ai-setup:/opt/ai-chat/creative-features:$PYTHONPATH
```

---

## ۶. Docker

```bash
# مشکل: permission denied on docker socket
sudo chmod 666 /var/run/docker.sock
# یا:
sudo usermod -aG docker $USER && newgrp docker

# مشکل: image build ناموفق
docker compose build --no-cache ai-chat

# مشکل: کانتینر restart loop می‌کند
docker compose logs ai-chat | tail -50

# مشکل: volume پر شده
docker system df
docker system prune -f  # پاک‌سازی ایمن

# مشکل: شبکه داخلی کار نمی‌کند
docker network ls
docker network inspect ai-chat-network
```

---

## ۷. ChromaDB / نالج

```bash
# بررسی تعداد اسناد
python3 -c "
import sys; sys.path.insert(0,'ai-setup')
from rag_engine import KnowledgeBase
kb = KnowledgeBase()
print(f'تعداد: {kb.count()}')
results = kb.search('تست جستجو', k=2)
for r in results:
    print(f'  - {r.metadata.get(\"filename\",\"?\")} | {r.page_content[:80]}')
"

# ریست ChromaDB (حذف و بازآموزش)
rm -rf chroma_data/
python3 -c "
import sys; sys.path.insert(0,'ai-setup')
from rag_engine import KnowledgeBase
kb = KnowledgeBase()
kb.add_folder('knowledge/')
print(f'✅ {kb.count()} تکه')
"

# مشکل: PDF فارسی خوانده نمی‌شود
python3 -c "
import fitz
doc = fitz.open('your_file.pdf')
text = doc[0].get_text()
print(f'کاراکتر: {len(text)} | نمونه: {text[:200]}')
"
# اگه خالی بود → PDF اسکن است → OCR لازم است
```

---

## ۸. صدا (Voice)

```bash
# بررسی Whisper
python3 -c "import whisper; m=whisper.load_model('base'); print('OK')"

# مشکل: میکروفن در مرورگر
# → باید از HTTPS یا localhost استفاده کنید
# برای HTTPS داخلی:
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365 -nodes -subj '/CN=localhost'
uvicorn main:app --ssl-keyfile key.pem --ssl-certfile cert.pem --port 8443
```

---

## ۹. لاگ‌ها

```bash
# لاگ سرور
journalctl -u ai-chat -f

# لاگ Docker
docker compose logs -f --tail=100

# لاگ بکاپ
cat /var/log/ai-chat-backup.log

# فعال کردن debug در uvicorn
uvicorn main:app --log-level debug --host 0.0.0.0 --port 8000
```
