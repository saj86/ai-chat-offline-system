# ================================================================
#  ۱۳. داستان‌ساز ناهنجاری (Anomaly Storyteller) — ایده کاملاً منحصربه‌فرد
#
#  وقتی AI یک ناهنجاری در داده پیدا می‌کند
#  به جای فقط گفتن "این عدد غیرعادی است"
#  یک روایت کامل می‌سازد: "دیروز ساعت ۱۴، دمای موتور M-001
#  ناگهان ۱۵ درجه بالا رفت. دقیقاً همزمان، جریان برق پایین آمد.
#  این الگو را ۳ ماه پیش هم قبل از خرابی بزرگ داشتیم."
#  سپس timeline بصری می‌سازد
# ================================================================

from fastapi import APIRouter, Depends
from 03_rag_engine import KnowledgeBase, get_llm
from 04_smart_query import SmartQueryEngine, get_db_url_for_module
from database import User
from main import get_current_user
import pandas as pd, json, numpy as np

router = APIRouter(prefix="/api/story", tags=["Anomaly Storyteller"])

@router.get("/anomaly/{equipment_id}")
async def tell_anomaly_story(
    equipment_id: str,
    lookback_days: int = 30,
    user: User = Depends(get_current_user)
):
    """
    روایت داستان‌گونه از ناهنجاری‌های یک تجهیز
    + timeline بصری + مقایسه با ناهنجاری‌های مشابه قدیمی
    """
    qe  = SmartQueryEngine(get_db_url_for_module("workorder"), KnowledgeBase())
    llm = get_llm()

    # داده تاریخی تجهیز
    history_sql = f"""
        SELECT DATE(created_date) as date,
               COUNT(*) as failures,
               MAX(repair_hours) as max_repair,
               SUM(repair_hours) as total_downtime
        FROM work_orders
        WHERE equipment_name LIKE '%{equipment_id}%'
          AND created_date >= DATE_SUB(NOW(), INTERVAL {lookback_days} DAY)
        GROUP BY DATE(created_date)
        ORDER BY date
    """
    df, _ = qe.execute_query(history_sql)

    if df.empty:
        return {"story": f"هیچ رکوردی برای {equipment_id} در {lookback_days} روز اخیر یافت نشد.", "timeline": []}

    # تشخیص ناهنجاری با Z-Score
    if len(df) > 3:
        df['z_score'] = (df['failures'] - df['failures'].mean()) / (df['failures'].std() + 0.001)
        anomalies = df[df['z_score'].abs() > 1.5]
    else:
        anomalies = df

    # جستجوی رویدادهای مشابه تاریخی
    similar_sql = f"""
        SELECT DATE(created_date) as date, COUNT(*) as failures
        FROM work_orders
        WHERE equipment_name LIKE '%{equipment_id}%'
          AND created_date < DATE_SUB(NOW(), INTERVAL {lookback_days} DAY)
          AND created_date >= DATE_SUB(NOW(), INTERVAL 365 DAY)
        GROUP BY DATE(created_date)
        HAVING failures >= {int(df['failures'].max()) if not df.empty else 3}
        ORDER BY date DESC LIMIT 3
    """
    similar_df, _ = qe.execute_query(similar_sql)

    # دانش فنی مرتبط
    docs = qe.kb.search(f"خرابی ناگهانی {equipment_id} الگو", k=4)
    context = "\n".join([d.page_content for d in docs])

    # ساخت داستان
    story_prompt = f"""تو یک کارآگاه داده صنعتی هستی. یک روایت جذاب و تحلیلی به فارسی بنویس.

تجهیز: {equipment_id}
داده {lookback_days} روز اخیر:
{df.to_string(index=False)}

ناهنجاری‌های تشخیص‌داده‌شده:
{anomalies[['date','failures']].to_string(index=False) if not anomalies.empty else "موردی یافت نشد"}

رویدادهای مشابه تاریخی:
{similar_df.to_string(index=False) if not similar_df.empty else "رکورد مشابهی یافت نشد"}

دانش فنی:
{context or "ندارد"}

روایت باید:
۱. با جمله‌ای جذاب شروع شود (مثل "دیروز ساعت ۱۴، اتفاق جالبی افتاد...")
۲. ناهنجاری را مثل یک داستان تعریف کند
۳. الگوی تاریخی را با رویدادهای گذشته مقایسه کند
۴. نتیجه‌گیری عملی داشته باشد
حداکثر ۱۵۰ کلمه."""

    story = llm.invoke(story_prompt)

    # ساخت timeline برای نمایش بصری
    timeline = []
    for _, row in df.iterrows():
        is_anomaly = not anomalies.empty and str(row['date']) in anomalies['date'].astype(str).values
        timeline.append({
            "date": str(row['date']),
            "failures": int(row['failures']),
            "downtime": float(row['total_downtime'] or 0),
            "is_anomaly": is_anomaly,
            "severity": "high" if is_anomaly and row['failures'] > df['failures'].mean()*2 else ("medium" if is_anomaly else "normal")
        })

    return {
        "equipment": equipment_id,
        "story": story,
        "timeline": timeline,
        "anomaly_count": len(anomalies),
        "similar_historical": similar_df.to_dict(orient="records") if not similar_df.empty else []
    }
