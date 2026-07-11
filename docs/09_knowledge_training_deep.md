# 📚 راهنمای عمیق آموزش نالج (Knowledge Base)

کیفیت پاسخ‌های دستیار هوشمند مستقیماً به کیفیت نالجی که بهش می‌دید بستگی داره.
این بخش همه چیزهایی که برای آموزش کامل لازم دارید رو پوشش می‌ده.

## ══════════════════════════════════
##  چه نوع نالجی باید اضافه کنید؟ (۶ دسته)
## ══════════════════════════════════

### ۱. مستندات فنی تجهیزات (Equipment Manuals)
```
knowledge/technical/
├── pump_p003_manual_fa.pdf       ← دفترچه فنی پمپ
├── compressor_maintenance.pdf    ← راهنمای نگهداری کمپرسور
└── electrical_standards.docx     ← استانداردهای برق
```
**چرا مهمه:** وقتی کاربر می‌پرسه «چرا پمپ خراب میشه؟»، AI این مستندات رو می‌خونه
و علت‌های مشخص‌شده در دفترچه فنی واقعی رو پیدا می‌کنه — نه فقط حدس عمومی.

### ۲. رویه‌ها و دستورالعمل‌های کاری (SOP - Standard Operating Procedures)
```
knowledge/procedures/
├── sop_pm_pump.pdf               ← رویه PM پمپ‌ها
├── sop_safety_lockout.pdf        ← رویه قفل ایمنی
└── sop_spare_parts_order.docx    ← رویه سفارش قطعه
```

### ۳. قوانین و تعاریف بیزینس (Business Rules)
از طریق متن مستقیم یا فایل — مثل آنچه قبلاً در `06_knowledge_samples/business_rules.md` دادیم.
این‌ها **مهم‌ترین** نوع نالج هستن چون مستقیماً نحوه محاسبه و تفسیر داده رو تعیین می‌کنن.

### ۴. تاریخچه و دانش سازمانی (Tribal Knowledge)
تجربیات کارشناسان قدیمی که جایی نوشته نشده — این‌ها رو باید از مصاحبه استخراج و مستند کنید:
```
knowledge/tribal_knowledge/
└── senior_technician_notes.md
```
مثال محتوا:
```markdown
## نکات تجربی استاد علی‌رضایی (۲۰ سال سابقه)
- پمپ‌های سری P-00x وقتی صدای "ویز ویز" می‌دهند معمولاً کاویتاسیون دارند نه بیرینگ
- بعد از تعمیرات بزرگ، حتماً ۴۸ ساعت با دور پایین تست شوند
- در فصل تابستان، دمای روغن گیربکس باید ۵ درجه پایین‌تر از حد معمول تنظیم شود
```

### ۵. نمونه سوال-پاسخ (Few-Shot Examples) — برای دقت بهتر Text2SQL
```
knowledge/sql_examples/
└── domain_specific_queries.md
```
هرچی نمونه بیشتری از سوال فارسی + SQL درست بدید، دقت تبدیل بهتر می‌شه.

### ۶. واژه‌نامه و مترادف‌ها (Glossary)
فارسی صنعتی پر از کلمات محلی و مترادف است:
```markdown
# واژه‌نامه — مترادف‌های رایج

پمپ = تلمبه (در برخی مناطق)
دستور کار = WO = Work Order = کار سفارش
خرابی = عیب = ایراد = نقص = فالت
نگهداری پیشگیرانه = PM = سرویس دوره‌ای = بازدید برنامه‌ای
موجودی = استاک = inventory
```

## ══════════════════════════════════
##  چک‌لیست آموزش کامل (مرحله‌به‌مرحله)
## ══════════════════════════════════

```bash
mkdir -p knowledge/{technical,procedures,business,tribal_knowledge,sql_examples,glossary,farsi_pdfs}
```

| # | کار | فایل/پوشه | اولویت |
|---|---|---|---|
| ۱ | دفترچه فنی هر تجهیز حیاتی | technical/ | بالا |
| ۲ | رویه‌های PM و ایمنی | procedures/ | بالا |
| ۳ | تعاریف KPI و آستانه‌ها | business/ | بسیار بالا |
| ۴ | مصاحبه با کارشناسان قدیمی | tribal_knowledge/ | متوسط |
| ۵ | ۲۰-۳۰ نمونه سوال-SQL واقعی | sql_examples/ | بالا |
| ۶ | واژه‌نامه مترادف‌ها | glossary/ | متوسط |

## ══════════════════════════════════
##  اسکریپت آموزش کامل با تگ‌گذاری
## ══════════════════════════════════

```python
from rag_engine import KnowledgeBase

kb = KnowledgeBase()

# هر دسته با تگ جدا — برای جستجوی دقیق‌تر بعداً
kb.add_folder("knowledge/technical",        tag="technical")
kb.add_folder("knowledge/procedures",       tag="sop")
kb.add_folder("knowledge/business",         tag="business")
kb.add_folder("knowledge/tribal_knowledge", tag="tribal")
kb.add_folder("knowledge/sql_examples",     tag="sql_examples")
kb.add_folder("knowledge/glossary",         tag="glossary")
kb.add_folder("knowledge/farsi_pdfs",       tag="farsi")

print(f"✅ مجموع: {kb.count()} تکه دانش آموزش دید")
```

## ══════════════════════════════════
##  چطور بفهمیم نالج کافی هست یا نه؟
## ══════════════════════════════════

اسکریپت تست کیفیت پاسخ:

```python
# test_knowledge_quality.py
from rag_engine import KnowledgeBase

kb = KnowledgeBase()

test_questions = [
    "آستانه دمای بحرانی موتور چند درجه است؟",
    "علت رایج خرابی سیل مکانیکی پمپ چیست؟",
    "رویه ایمنی قفل قبل از تعمیر چیست؟",
    "تعریف MTBF قابل قبول برای کمپرسور؟",
]

for q in test_questions:
    docs = kb.search(q, k=3)
    if not docs or len(docs[0].page_content) < 50:
        print(f"⚠️  نالج ناکافی برای: {q}")
    else:
        print(f"✅ پاسخ یافت شد برای: {q}")
        print(f"   منبع: {docs[0].metadata.get('filename', '?')}")
```

اگر برای سوالات کلیدی کسب‌وکارتان "نالج ناکافی" دیدید، یعنی باید سند بیشتری اضافه کنید.

## ══════════════════════════════════
##  به‌روزرسانی نالج (وقتی رویه‌ها عوض می‌شن)
## ══════════════════════════════════

```python
# حذف نالج قدیمی یک دسته خاص و جایگزینی
from rag_engine import KnowledgeBase
import chromadb

kb = KnowledgeBase()
client = chromadb.PersistentClient(path="./chroma_data")
collection = client.get_collection("business_knowledge")

# حذف همه چیزهای با تگ مشخص
collection.delete(where={"tag": "business"})

# اضافه کردن نسخه جدید
kb.add_folder("knowledge/business_v2", tag="business")
```

## ══════════════════════════════════
##  نکات کلیدی برای کیفیت بهتر فارسی
## ══════════════════════════════════

1. **یکدست‌سازی اعداد**: همیشه چه فارسی (۱۲۳) چه انگلیسی (123) — تابع `clean_farsi()` این کار رو خودکار می‌کنه
2. **پاراگراف‌بندی واضح**: PDF هایی که پاراگراف مشخص دارن بهتر chunk می‌شن
3. **جدول‌ها را به متن تبدیل کنید**: جدول‌های پیچیده در PDF گاهی به‌خوبی استخراج نمی‌شن — بهتره خلاصه متنی هم اضافه کنید
4. **حداکثر ۸۰۰ کاراکتر هر chunk**: تنظیم `chunk_size=800` در `RecursiveCharacterTextSplitter` برای فارسی مناسب است (فارسی فشرده‌تر از انگلیسی است)
