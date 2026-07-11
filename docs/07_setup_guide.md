# راهنمای کامل نصب و راه‌اندازی
# از صفر تا سیستم هوشمند کاملاً آفلاین

## ══════════════════════════════════
##  ساختار کامل پروژه
## ══════════════════════════════════

```
ai-chat-system/
├── backend/
│   ├── main.py                  ← FastAPI اصلی
│   ├── database.py              ← مدل‌های دیتابیس
│   ├── sso.py                   ← احراز هویت چند-سیستمی
│   ├── seed.py                  ← داده اولیه
│   ├── 03_rag_engine.py         ← موتور RAG و یادگیری
│   ├── 04_smart_query.py        ← Text2SQL هوشمند
│   ├── 05_api_endpoints.py      ← API چت
│   ├── requirements.txt
│   └── .env
├── knowledge/
│   ├── business/                ← PDF/Word قوانین بیزینس
│   ├── technical/               ← مستندات فنی
│   ├── farsi_pdfs/              ← PDF های فارسی آموزشی
│   └── sql_examples/            ← نمونه SQL برای آموزش
├── chroma_data/                 ← Vector DB (خودکار ساخته می‌شود)
├── widget.js                    ← گجت چت
└── ai-chat-v5.html              ← UI اصلی
```

## ══════════════════════════════════
##  مرحله ۱ — نصب خودکار
## ══════════════════════════════════

```bash
# دانلود و اجرای اسکریپت نصب
bash 02_install.sh
```

این اسکریپت:
- سخت‌افزار را تشخیص می‌دهد
- مدل مناسب را انتخاب می‌کند
- Ollama نصب می‌کند
- مدل‌ها را دانلود می‌کند
- Python packages نصب می‌کند
- فایل .env می‌سازد

## ══════════════════════════════════
##  مرحله ۲ — تنظیم دیتابیس‌ها
## ══════════════════════════════════

فایل `.env` را ویرایش کنید:

```env
# دیتابیس اصلی سیستم (کاربران و دسترسی‌ها)
DB_URL=postgresql://user:pass@localhost:5432/ai_chat_db

# دیتابیس هر ماژول (می‌تواند یکی باشد یا جداگانه)
DB_WORKORDER=postgresql://user:pass@localhost:5432/erp_db
DB_WAREHOUSE=postgresql://user:pass@localhost:5432/wms_db
DB_PRODUCTION=postgresql://user:pass@localhost:5432/mes_db
DB_FINANCE=postgresql://user:pass@localhost:5432/acc_db
DB_HR=postgresql://user:pass@localhost:5432/hr_db
```

## ══════════════════════════════════
##  مرحله ۳ — آموزش بیزینس (مهم‌ترین مرحله)
## ══════════════════════════════════

### روش الف — بارگذاری PDF و Word

```bash
# ساختار پوشه‌های آموزشی
mkdir -p knowledge/business knowledge/technical knowledge/farsi_pdfs

# کپی فایل‌های آموزشی
cp /your/path/*.pdf knowledge/business/
cp /your/path/*.docx knowledge/technical/
```

```python
# اجرای آموزش
python -c "
from backend.rag_engine import KnowledgeBase
kb = KnowledgeBase()

# بارگذاری همه پوشه‌ها
kb.add_folder('knowledge/business',   tag='business')
kb.add_folder('knowledge/technical',  tag='technical')
kb.add_folder('knowledge/farsi_pdfs', tag='farsi')

print(f'تعداد اسناد: {kb.count()}')
"
```

### روش ب — آموزش از API (برای ادمین)

```bash
# لاگین و گرفتن توکن
TOKEN=$(curl -s -X POST http://localhost:8000/api/auth/login \
  -d "username=ali.ahmadi&password=Ali@1234" | jq -r .access_token)

# اضافه کردن متن بیزینس
curl -X POST http://localhost:8000/api/chat/learn/text \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "text": "خرابی بحرانی: توقف بیش از ۴ ساعت. MTBF پمپ قابل قبول: 8760 ساعت",
    "category": "maintenance_rules"
  }'

# بارگذاری پوشه
curl -X POST http://localhost:8000/api/chat/learn/folder \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"folder_path": "/app/knowledge/business", "tag": "business"}'

# بررسی وضعیت دانش‌نامه
curl http://localhost:8000/api/chat/learn/status \
  -H "Authorization: Bearer $TOKEN"
```

### روش ج — آموزش نمونه SQL

```python
from backend.rag_engine import KnowledgeBase

kb = KnowledgeBase()

# اضافه کردن نمونه SQL برای Text2SQL بهتر
kb.add_business_text("""
سوال: خرابی‌های این ماه کدامند؟
SQL: SELECT equipment_name, COUNT(*) as count FROM work_orders
     WHERE MONTH(created_date)=MONTH(NOW()) GROUP BY equipment_name ORDER BY count DESC;

سوال: قطعات یدکی بحرانی؟
SQL: SELECT part_name, current_stock FROM spare_parts
     WHERE current_stock <= reorder_point AND is_critical=1;
""", category="sql_examples")
```

## ══════════════════════════════════
##  مرحله ۴ — راه‌اندازی سرور
## ══════════════════════════════════

```bash
# ساخت جداول و داده اولیه
python backend/seed.py

# اجرای سرور
uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload

# یا با systemd برای production:
sudo systemctl start ai-chat
```

## ══════════════════════════════════
##  مرحله ۵ — تست سیستم
## ══════════════════════════════════

```bash
# تست health
curl http://localhost:8000/api/health

# تست کوئری هوشمند
curl -X POST http://localhost:8000/api/chat/query \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "question": "خرابی‌های تکراری این ماه کدامند و علت احتمالی چیست؟",
    "module_id": "workorder"
  }'
```

## ══════════════════════════════════
##  بهینه‌سازی برای CPU
## ══════════════════════════════════

```env
# در .env برای سرور CPU-only
CPU_ONLY=true
NUM_THREADS=8          # = تعداد هسته CPU
LLM_MODEL=qwen2.5:7b-instruct-q4_K_M   # کوانتیزه‌شده = سریع‌تر
```

```python
# در rag_engine.py — تنظیمات CPU
options = {
    "num_thread": 8,     # استفاده از همه هسته‌ها
    "num_gpu": 0,        # بدون GPU
    "num_batch": 128,    # batch کوچک‌تر = RAM کمتر
    "num_ctx": 2048,     # context کوچک‌تر = سریع‌تر
}
```

## ══════════════════════════════════
##  نکات مهم PDF فارسی
## ══════════════════════════════════

برای بهترین نتیجه از PDF فارسی:

1. **PDF searchable باشد** — نه اسکن تصویری
2. اگر PDF اسکن است → از OCR استفاده کنید:
   ```bash
   pip install pytesseract pillow
   # نصب Tesseract با پشتیبانی فارسی:
   apt-get install tesseract-ocr tesseract-ocr-fas
   ```
3. **نام فایل‌ها فارسی نباشد** — از نام انگلیسی استفاده کنید
4. هر PDF نباید بیش از ۵۰۰ صفحه باشد — بزرگتر را تقسیم کنید
