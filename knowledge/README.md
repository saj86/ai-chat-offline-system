# 📂 راهنمای پوشه‌های نالج

## نحوه استفاده
فایل‌های PDF، Word، Excel خود را در پوشه‌های مناسب بریزید،
سپس دستور آموزش را اجرا کنید.

## پوشه‌ها

### technical/ — مستندات فنی تجهیزات
- دفترچه راهنمای پمپ‌ها، موتورها، کمپرسورها
- کاتالوگ تجهیزات
- نقشه‌های فنی (متن)

### business/ — قوانین بیزینس
- تعریف KPI و آستانه‌های هشدار
- رویه‌های مالی و گزارش‌دهی
- فایل نمونه: knowledge_samples/business_rules.md

### procedures/ — رویه‌های کاری (SOP)
- دستورالعمل PM
- رویه‌های ایمنی (Lockout/Tagout)
- چک‌لیست‌های بازرسی

### farsi_pdfs/ — PDF فارسی عمومی
- هر سند فارسی مرتبط با کسب‌وکار
- گزارش‌های قبلی
- استانداردهای داخلی

### sql_examples/ — نمونه SQL
- فایل نمونه: knowledge_samples/sql_examples.md
- هر سوال+SQL واقعی که از سیستم می‌پرسید

### tribal_knowledge/ — دانش تجربی
- مصاحبه با کارشناسان قدیمی
- نکات غیرمستند
- تجربیات گذشته

## دستور آموزش

```bash
python3 -c "
from ai_setup.rag_engine import KnowledgeBase
kb = KnowledgeBase()
kb.add_folder('knowledge/', tag='all')
print(f'✅ {kb.count()} تکه دانش آموزش دید')
"
```
