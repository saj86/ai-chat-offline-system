# ================================================================
#  ۸. شبیه‌ساز سناریو «اگر-آنگاه» (What-If Simulator)
#
#  ایده: مدیر می‌پرسد "اگر یک شیفت اضافه کنیم تولید چقدر میشه؟"
#  یا "اگر بودجه نگهداری ۲۰٪ کم بشه چه ریسکی داریم؟"
#  AI بر اساس داده‌های تاریخی + دانش بیزینس شبیه‌سازی می‌کند
# ================================================================

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from 03_rag_engine import KnowledgeBase, get_llm
from 04_smart_query import SmartQueryEngine, get_db_url_for_module
from database import get_db, User
from main import get_current_user

router = APIRouter(prefix="/api/simulate", tags=["What-If Simulator"])

class SimulationRequest(BaseModel):
    scenario: str           # "اگر یک شیفت اضافه کنیم"
    module_id: str = "production"
    baseline_period_days: int = 90

@router.post("/whatif")
async def whatif_simulation(
    req: SimulationRequest,
    user: User = Depends(get_current_user)
):
    """
    شبیه‌سازی سناریوهای فرضی بر اساس داده واقعی + دانش بیزینس
    """
    qe = SmartQueryEngine(get_db_url_for_module(req.module_id), KnowledgeBase())
    llm = get_llm()

    # داده پایه واقعی برای مقایسه
    baseline_sql = f"""
        SELECT AVG(produced_qty) as avg_production,
               AVG(rejected_qty) as avg_rejection,
               COUNT(DISTINCT production_date) as days
        FROM production_log
        WHERE production_date >= DATE_SUB(NOW(), INTERVAL {req.baseline_period_days} DAY)
    """
    df, _ = qe.execute_query(baseline_sql)
    baseline = df.to_dict(orient="records")[0] if not df.empty else {}

    # دانش بیزینس مرتبط
    docs = qe.kb.search(req.scenario, k=5)
    context = "\n".join([d.page_content for d in docs])

    prompt = f"""تو یک تحلیلگر سناریو (What-If Analysis) هستی. به فارسی پاسخ بده.

داده‌های واقعی پایه ({req.baseline_period_days} روز اخیر):
{baseline}

دانش بیزینس مرتبط:
{context or "اطلاعات خاصی موجود نیست"}

سناریوی فرضی کاربر:
"{req.scenario}"

لطفاً:
۱. تخمین عددی اثر این سناریو را بزن (با ذکر دلیل محاسبه)
۲. ریسک‌های احتمالی این تغییر را لیست کن
۳. شرایط موفقیت این سناریو چیست؟
۴. یک سناریوی جایگزین بهتر (اگر وجود دارد) پیشنهاد بده

فرمت: عدد + درصد تغییر + سطح اطمینان (کم/متوسط/زیاد)
"""
    result = llm.invoke(prompt)

    return {
        "scenario": req.scenario,
        "baseline_data": baseline,
        "simulation_result": result,
        "knowledge_sources": [d.metadata.get("filename", "?") for d in docs]
    }
