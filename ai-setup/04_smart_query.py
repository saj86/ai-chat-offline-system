# ================================================================
#  04_smart_query.py
#  موتور کوئری هوشمند — Text2SQL + تحلیل + پیشنهاد
# ================================================================

from langchain_community.llms import Ollama
from langchain.prompts import PromptTemplate
import sqlalchemy as sa
import pandas as pd
import json, re, os
from dotenv import load_dotenv
from 03_rag_engine import KnowledgeBase, SmartAnalyst, get_llm, clean_farsi

load_dotenv()

# ════════════════════════════════════════════════════════════════
#  Text2SQL — تبدیل سوال فارسی به SQL
# ════════════════════════════════════════════════════════════════

TEXT2SQL_PROMPT = PromptTemplate(
    input_variables=["schema", "question", "business_context", "examples"],
    template="""تو یک متخصص SQL هستی. فقط کوئری SQL بنویس و هیچ توضیحی نده.

## Schema دیتابیس:
{schema}

## قوانین بیزینس:
{business_context}

## نمونه‌های مشابه:
{examples}

## سوال کاربر:
{question}

## قوانین SQL:
- فقط SELECT بنویس (هیچ INSERT/UPDATE/DELETE نه)
- از اسامی جداول و ستون‌ها دقیقاً استفاده کن
- اگر تاریخ فارسی بود، آن را به میلادی تبدیل نکن — از LIKE استفاده کن
- LIMIT 1000 همیشه اضافه کن
- فقط SQL بنویس، هیچ چیز دیگری نه

```sql"""
)

ANALYSIS_PROMPT = PromptTemplate(
    input_variables=["question", "sql", "data_summary", "business_context", "anomalies"],
    template="""تو یک دستیار تحلیل داده هوشمند هستی. به فارسی پاسخ کامل بده.

## سوال کاربر:
{question}

## کوئری اجرا شده:
{sql}

## خلاصه داده:
{data_summary}

## زمینه بیزینس:
{business_context}

## موارد غیرعادی شناسایی‌شده:
{anomalies}

## پاسخ خود را در این قالب بنویس:

### 📊 خلاصه نتایج
[۲-۳ جمله درباره یافته اصلی]

### 🔍 تحلیل دقیق
[بررسی الگوها، روندها، مقایسه‌ها]

### ⚠️ نکات هشدار
[موارد غیرعادی یا نگران‌کننده]

### 💡 پیشنهادات
[حداقل ۳ اقدام عملی]

### 🔮 پیش‌بینی
[اگر این روند ادامه یابد چه اتفاقی می‌افتد]
"""
)


class SmartQueryEngine:
    """موتور کوئری هوشمند"""

    def __init__(self, db_url: str, kb: KnowledgeBase):
        self.engine = sa.create_engine(db_url)
        self.kb = kb
        self.llm = get_llm()
        self.analyst = SmartAnalyst(kb)
        self._schema_cache = None
        self._query_history = []

    # ── Schema ──
    def get_schema(self) -> str:
        if self._schema_cache:
            return self._schema_cache
        inspector = sa.inspect(self.engine)
        schema_parts = []
        for table in inspector.get_table_names():
            cols = inspector.get_columns(table)
            col_defs = ", ".join([f"{c['name']} ({c['type']})" for c in cols])
            schema_parts.append(f"جدول {table}: {col_defs}")
        self._schema_cache = "\n".join(schema_parts)
        return self._schema_cache

    # ── Text2SQL ──
    def generate_sql(self, question: str) -> str:
        # جستجوی نمونه‌های مشابه از دانش‌نامه
        examples_docs = self.kb.search(f"SQL کوئری {question}", k=3, filter_tag="sql_examples")
        examples = "\n".join([d.page_content for d in examples_docs]) or "نمونه‌ای موجود نیست"

        # قوانین بیزینس مرتبط
        biz_docs = self.kb.search(question, k=3, filter_tag="business")
        biz_context = "\n".join([d.page_content for d in biz_docs]) or ""

        prompt = TEXT2SQL_PROMPT.format(
            schema=self.get_schema(),
            question=question,
            business_context=biz_context,
            examples=examples
        )

        response = self.llm.invoke(prompt)

        # استخراج SQL از پاسخ
        sql = self._extract_sql(response)
        return sql

    def _extract_sql(self, text: str) -> str:
        # پیدا کردن SQL بین ```sql و ```
        match = re.search(r'```sql\s*(.*?)\s*```', text, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        # یا فقط SELECT
        match = re.search(r'(SELECT\s+.*?)(?:;|$)', text, re.DOTALL | re.IGNORECASE)
        if match:
            return match.group(1).strip()
        return text.strip()

    # ── اجرای کوئری ──
    def execute_query(self, sql: str) -> tuple[pd.DataFrame, str]:
        """اجرای SQL و برگرداندن DataFrame + خلاصه"""
        try:
            # فقط SELECT مجاز است
            clean_sql = sql.strip().upper()
            if not clean_sql.startswith("SELECT"):
                raise ValueError("فقط کوئری SELECT مجاز است")

            with self.engine.connect() as conn:
                df = pd.read_sql(sql, conn)

            summary = self._summarize_dataframe(df)
            return df, summary

        except Exception as e:
            return pd.DataFrame(), f"خطا: {str(e)}"

    def _summarize_dataframe(self, df: pd.DataFrame) -> str:
        """خلاصه آماری از DataFrame"""
        if df.empty:
            return "هیچ نتیجه‌ای یافت نشد"

        summary = f"تعداد ردیف: {len(df)} | ستون‌ها: {', '.join(df.columns.tolist())}\n"

        for col in df.columns:
            if df[col].dtype in ['int64', 'float64']:
                summary += f"{col}: min={df[col].min():.1f}, max={df[col].max():.1f}, avg={df[col].mean():.1f}\n"
            elif df[col].dtype == 'object':
                top = df[col].value_counts().head(3)
                summary += f"{col}: {', '.join([f'{k}({v})' for k,v in top.items()])}\n"
        return summary

    # ── تشخیص موارد غیرعادی ──
    def detect_anomalies(self, df: pd.DataFrame) -> str:
        """تشخیص موارد غیرعادی در داده"""
        anomalies = []
        for col in df.columns:
            if df[col].dtype in ['int64', 'float64']:
                mean = df[col].mean()
                std  = df[col].std()
                outliers = df[df[col] > mean + 2*std]
                if len(outliers) > 0:
                    anomalies.append(
                        f"⚠️ ستون {col}: {len(outliers)} مقدار غیرعادی (بیش از {mean+2*std:.1f})"
                    )
        return "\n".join(anomalies) if anomalies else "موردی غیرعادی یافت نشد"

    # ── پاسخ کامل ──
    def full_answer(self, question: str) -> dict:
        """پاسخ کامل: SQL + داده + تحلیل + پیشنهاد"""

        # ۱. تولید SQL
        sql = self.generate_sql(question)

        # ۲. اجرا
        df, summary = self.execute_query(sql)

        # ۳. تشخیص ناهنجاری
        anomalies = self.detect_anomalies(df) if not df.empty else ""

        # ۴. زمینه بیزینس
        biz_docs = self.kb.search(question, k=3)
        biz_context = "\n".join([d.page_content for d in biz_docs])

        # ۵. تحلیل هوشمند
        analysis_prompt = ANALYSIS_PROMPT.format(
            question=question,
            sql=sql,
            data_summary=summary,
            business_context=biz_context or "اطلاعات بیزینس موجود نیست",
            anomalies=anomalies
        )
        analysis = self.llm.invoke(analysis_prompt)

        # ۶. ذخیره در تاریخچه
        self._query_history.append({
            "question": question,
            "sql": sql,
            "rows": len(df)
        })

        return {
            "sql": sql,
            "data": df.to_dict(orient="records") if not df.empty else [],
            "summary": summary,
            "analysis": analysis,
            "anomalies": anomalies,
            "chart_config": self._suggest_chart(df),
            "sources": [d.metadata.get("filename","?") for d in biz_docs]
        }

    def _suggest_chart(self, df: pd.DataFrame) -> dict:
        """پیشنهاد نوع نمودار مناسب"""
        if df.empty:
            return {}
        num_cols = df.select_dtypes(include=['number']).columns.tolist()
        cat_cols = df.select_dtypes(include=['object']).columns.tolist()

        if len(cat_cols) >= 1 and len(num_cols) >= 1:
            if len(df) <= 10:
                return {"type": "bar", "x": cat_cols[0], "y": num_cols[0]}
            else:
                return {"type": "line", "x": cat_cols[0], "y": num_cols[0]}
        elif len(num_cols) >= 2:
            return {"type": "scatter", "x": num_cols[0], "y": num_cols[1]}
        return {"type": "table"}

    # ── تشخیص مشکل خاص ──
    def diagnose_failure(self, entity_name: str, entity_type: str = "قطعه") -> dict:
        """
        تشخیص خودکار مشکل
        مثال: diagnose_failure("پمپ P-003", "پمپ")
        """
        # کوئری تاریخچه خرابی
        sql = f"""
        SELECT * FROM work_orders
        WHERE equipment_name LIKE '%{entity_name}%'
          AND status = 'closed'
        ORDER BY created_date DESC
        LIMIT 50
        """
        df, _ = self.execute_query(sql)
        data = df.to_dict(orient="records") if not df.empty else []

        # تشخیص
        diagnosis = self.analyst.diagnose_problem(entity_name, data)

        return {
            "entity": entity_name,
            "failure_count": len(data),
            "diagnosis": diagnosis,
            "data": data[:10]
        }
