# 🧠 دستیار هوشمند داده — سیستم کاملاً آفلاین

> نسخه: ۱.۰ | زبان: فارسی | مدل: Qwen2.5 | آفلاین: ۱۰۰٪

---

## 📁 ساختار پروژه

```
ai-chat-offline-system/
│
├── 📄 README.md                    ← همین فایل — شروع اینجا
│
├── 🖥️  ui/
│   ├── dashboard.html              ← رابط کاربری اصلی (همین رو باز کنید!)
│   └── widget.js                   ← گجت چت قابل embed با SSO خودکار
│
├── ⚙️  backend/
│   ├── main.py                     ← FastAPI — هسته اصلی سرور
│   ├── database.py                 ← مدل‌های دیتابیس (کاربران/دسترسی/لاگ)
│   ├── sso.py                      ← احراز هویت چندگانه (JWT/Session/LDAP/APIKey)
│   ├── seed.py                     ← ایجاد داده اولیه و کاربران نمونه
│   ├── requirements.txt            ← کتابخانه‌های Python مورد نیاز
│   ├── .env.example                ← نمونه تنظیمات (کپی کنید به .env)
│   ├── sso_examples.md             ← راهنمای ادغام SSO با PHP/Django/ASP.NET
│   └── sso_test.html               ← صفحه تست تعاملی SSO
│
├── 🤖  ai-setup/
│   ├── 02_install.sh               ← نصب خودکار (CPU/GPU تشخیص می‌دهد)
│   ├── 03_rag_engine.py            ← موتور RAG — یادگیری PDF/Word/Excel فارسی
│   ├── 04_smart_query.py           ← Text2SQL هوشمند + تشخیص ناهنجاری
│   ├── 05_api_endpoints.py         ← API چت (streaming هم دارد)
│   ├── 08_smart_chatbot.py         ← چت‌بات با تشخیص نیت
│   └── knowledge_samples/
│       ├── business_rules.md       ← نمونه قوانین بیزینس برای آموزش
│       └── sql_examples.md         ← نمونه SQL برای آموزش Text2SQL
│
├── ✨  creative-features/           ← ویژگی‌های خلاقانه پیشرفته
│   ├── 01_digital_twin.py          ← پایش real-time + پیش‌بینی خرابی
│   ├── 02_voice_query.py           ← پرسش صوتی فارسی (Whisper آفلاین)
│   ├── 03_image_diagnosis.py       ← تشخیص عیب از تصویر (LLaVA)
│   ├── 04_proactive_alert.py       ← هشدار پیشگیرانه خودکار
│   ├── 05_auto_report.py           ← گزارش PDF خودکار با نمودار
│   ├── 06_benchmark_ai.py          ← مقایسه با استاندارد جهانی صنعت
│   ├── 07_offline_translator.py    ← مترجم اسناد خارجی به فارسی
│   ├── 08_offline_simulator.py     ← شبیه‌ساز «اگر-آنگاه»
│   ├── 09_offline_voice_summary.py ← خلاصه صوتی روزانه (پادکست کارخانه)
│   ├── 10_offline_knowledge_graph.py← گراف روابط تجهیزات / اثر دومینو
│   ├── 11_pattern_memory.py        ← حافظه الگو / پیشنهاد هوشمند
│   ├── 12_smart_dashboard_builder.py← «یه داشبورد بساز» → AI خودکار می‌سازد
│   ├── 13_anomaly_story.py         ← داستان‌ساز ناهنجاری + timeline
│   └── requirements_extra.txt
│
├── 🔌  examples/                    ← نمونه embed گجت با هر روش احراز هویت
│   ├── embed_jwt_example.html       ← سیستم‌های دارای JWT
│   ├── embed_session_php_example.php← PHP/Django/ASP.NET Session
│   ├── embed_apikey_mobile_example.html ← اپ موبایل با API Key
│   └── embed_ldap_example.html      ← Active Directory / LDAP
│
├── 🛠️  scripts/
│   ├── backup.sh                   ← بکاپ کامل با لاگ رنگی
│   └── add_new_system.sh           ← اضافه کردن دیتابیس جدید
│
├── 📚  docs/
│   ├── 01_hardware_select.md       ← انتخاب مدل بر اساس CPU/GPU
│   ├── 07_setup_guide.md           ← راهنمای نصب کامل
│   └── 09_knowledge_training_deep.md ← آموزش عمیق نالج
│
└── 📂  knowledge/                   ← پوشه‌های نالج (PDF/Word بریزید اینجا)
    ├── technical/                  ← مستندات فنی تجهیزات
    ├── business/                   ← قوانین و تعاریف بیزینس
    ├── procedures/                 ← رویه‌های کاری (SOP)
    ├── farsi_pdfs/                 ← PDF های فارسی آموزشی
    ├── sql_examples/               ← نمونه SQL برای آموزش
    └── tribal_knowledge/           ← دانش تجربی کارشناسان
```

---

## 🚀 شروع سریع — ۳ دقیقه

### قدم ۱: نمایش UI (همین الان، بدون نصب)
فایل `ui/dashboard.html` را در مرورگر باز کنید.
همه قابلیت‌های نمایشی فوری کار می‌کنند.

### قدم ۲: نصب کامل سیستم

```bash
# اجرای نصب خودکار (CPU/GPU تشخیص می‌دهد)
bash ai-setup/02_install.sh
```

### قدم ۳: تنظیم دیتابیس

```bash
cp backend/.env.example backend/.env
nano backend/.env
# DB_WORKORDER=mssql+pyodbc://sa:pass@host:1433/erp_db?driver=ODBC+Driver+17+for+SQL+Server
```

### قدم ۴: آموزش نالج

```bash
cp /your/manuals/*.pdf knowledge/farsi_pdfs/
python3 -c "
from ai_setup.rag_engine import KnowledgeBase
kb = KnowledgeBase()
kb.add_folder('knowledge/')
print(f'✅ {kb.count()} تکه دانش یاد گرفته شد')
"
```

### قدم ۵: اجرا

```bash
cd backend
python seed.py
uvicorn main:app --host 0.0.0.0 --port 8000
```

بروید به: **http://localhost:8000** یا فایل `ui/dashboard.html` را باز کنید.

---

## 💾 بکاپ و انتقال به سرور

### بکاپ دستی:
```bash
bash scripts/backup.sh
```

### بکاپ خودکار شبانه:
```bash
(crontab -l 2>/dev/null; echo "0 2 * * * /app/scripts/backup.sh") | crontab -
```

### انتقال به سرور جدید:
```bash
# ۱. ارسال بکاپ
scp /backup/ai-chat-backup-*.tar.gz user@NEW_SERVER:/home/user/

# ۲. روی سرور جدید بازیابی
tar -xzf ai-chat-backup-*.tar.gz
cp -r ai-chat-*/chroma_data ai-chat-*/knowledge ai-chat-*/.env ./
uvicorn main:app --host 0.0.0.0 --port 8000
```

### اضافه کردن دیتابیس/سیستم جدید:
```bash
bash scripts/add_new_system.sh
```

---

## 🔌 اتصال به دیتابیس‌ها

| دیتابیس | رشته اتصال |
|---|---|
| SQL Server | `mssql+pyodbc://sa:pass@host:1433/db?driver=ODBC+Driver+17+for+SQL+Server` |
| PostgreSQL | `postgresql://user:pass@host:5432/db` |
| Oracle | `oracle+cx_oracle://user:pass@host:1521/SID` |
| MySQL | `mysql+pymysql://user:pass@host:3306/db` |
| MongoDB | `mongodb://user:pass@host:27017/db` |
| SQLite | `sqlite:///./local.db` |

---

## 🖥️ انتخاب مدل AI بر اساس سخت‌افزار

| سخت‌افزار | RAM | مدل پیشنهادی | سرعت |
|---|---|---|---|
| فقط CPU | ۸GB | `qwen2.5:3b` | ~۳۰ ثانیه |
| فقط CPU | ۱۶GB | `qwen2.5:7b-instruct-q4_K_M` ⭐ | ~۶۰ ثانیه |
| فقط CPU | ۳۲GB | `qwen2.5:14b-instruct-q4_K_M` | ~۹۰ ثانیه |
| GPU 6GB | ۱۶GB | `qwen2.5:7b` ⭐ | ~۵ ثانیه |
| GPU 12GB | ۱۶GB | `qwen2.5:14b` | ~۸ ثانیه |
| GPU 24GB | ۳۲GB | `qwen2.5:72b-q4` | ~۱۵ ثانیه |

---

## 🔐 احراز هویت (SSO)

چهار روش پشتیبانی می‌شود — پوشه `examples/` را ببینید:

| روش | فایل نمونه | مناسب برای |
|---|---|---|
| JWT | `embed_jwt_example.html` | اکثر سیستم‌های مدرن |
| Session/Cookie | `embed_session_php_example.php` | PHP / Django / ASP.NET |
| API Key | `embed_apikey_mobile_example.html` | اپ موبایل / سیستم‌های قدیمی |
| LDAP/AD | `embed_ldap_example.html` | سازمان‌های با Active Directory |

---

## ✨ ویژگی‌های خلاقانه (پوشه creative-features)

| شماره | نام | توضیح |
|---|---|---|
| ۱ | Digital Twin | پایش real-time سنسور + پیش‌بینی خرابی |
| ۲ | Voice Query | پرسش صوتی فارسی/انگلیسی/عربی آفلاین |
| ۳ | Image Diagnosis | عکس قطعه → تشخیص عیب (LLaVA) |
| ۴ | Proactive Alerts | هشدار قبل از وقوع + ایمیل خودکار |
| ۵ | Auto Reports | گزارش PDF ماهانه با نمودار فارسی |
| ۶ | Industry Benchmark | مقایسه KPI با استاندارد جهانی |
| ۷ | Offline Translator | ترجمه اسناد خارجی به نالج فارسی |
| ۸ | What-If Simulator | شبیه‌سازی سناریوهای فرضی |
| ۹ | Voice Briefing | پادکست صوتی روزانه کارخانه |
| ۱۰ | Knowledge Graph | گراف روابط تجهیزات / اثر دومینو |
| ۱۱ | Pattern Memory | یادگیری رفتار کاربر + پیشنهاد هوشمند |
| ۱۲ | Dashboard Builder | «یه داشبورد بساز» → AI خودکار می‌سازد |
| ۱۳ | Anomaly Storyteller | روایت داستان‌گونه ناهنجاری + timeline |

---

## 📚 آموزش نالج — ۶ دسته

```
knowledge/
├── technical/          ← دفترچه فنی تجهیزات (PDF)
├── business/           ← قوانین KPI، آستانه‌ها، تعاریف
├── procedures/         ← رویه PM، ایمنی، SOP
├── farsi_pdfs/         ← هر PDF فارسی مرتبط
├── sql_examples/       ← نمونه سوال-SQL برای دقت بهتر
└── tribal_knowledge/   ← دانش تجربی کارشناسان (مصاحبه)
```

```bash
# آموزش یکجا
python3 -c "
from ai_setup.rag_engine import KnowledgeBase
kb = KnowledgeBase()
kb.add_folder('knowledge/technical',  tag='technical')
kb.add_folder('knowledge/business',   tag='business')
kb.add_folder('knowledge/procedures', tag='sop')
kb.add_folder('knowledge/farsi_pdfs', tag='farsi')
kb.add_folder('knowledge/sql_examples', tag='sql')
print(f'✅ {kb.count()} تکه دانش آموزش دید')
"
```

---

## 🎤 فرمان‌های صوتی

در `ui/dashboard.html` دکمه 🎤 را **نگه دارید** (hold) → سوال بگویید → رها کنید.

کلیک کوتاه روی 🎤 → انتخاب زبان (فارسی / English / العربية)

---

## 👥 کاربران پیش‌فرض

| نام | نام کاربری | رمز | نقش |
|---|---|---|---|
| علی احمدی | `ali.ahmadi` | `Ali@1234` | ادمین کل |
| مریم کریمی | `m.karimi` | `Maryam@456` | مدیر ارشد |
| رضا محمدی | `r.mohammadi` | `Reza@789` | سرپرست تعمیرات |
| سارا حسینی | `s.hosseini` | `Sara@321` | مسئول انبار |
| امیر رضایی | `a.rezaei` | `Amir@654` | حسابدار |

---

## 🐛 عیب‌یابی سریع

| مشکل | راه‌حل |
|---|---|
| `ollama: not found` | `curl -fsSL https://ollama.com/install.sh \| sh` |
| پاسخ خیلی کند | مدل کوچک‌تر انتخاب کنید یا `NUM_THREADS` را بالا ببرید |
| خطای SQL Server | ODBC Driver 17 نصب کنید: `sudo apt install msodbcsql17` |
| خطای Oracle | Oracle Instant Client نصب و `LD_LIBRARY_PATH` تنظیم کنید |
| PDF فارسی نمی‌خواند | بررسی کنید متنی است نه اسکن، یا OCR انجام دهید |
| مرورگر میکروفن نمی‌دهد | HTTPS یا localhost استفاده کنید |

---

## 📞 مستندات API

بعد از اجرا: **http://localhost:8000/docs** (Swagger UI)

---

*ساخته شده با ❤️ برای سازمان‌های ایرانی — کاملاً آفلاین، کاملاً امن*
# ai-chat-offline-system
