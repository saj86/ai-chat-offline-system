# ================================================================
#  08_smart_chatbot.py
#  چت‌بات هوشمند — تحلیل، تشخیص مشکل، پیشنهاد
#  این فایل به main.py اضافه می‌شود
# ================================================================

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional, List
import json, os
from database import get_db, User
from main import get_current_user, log_action
from 03_rag_engine import KnowledgeBase, get_llm
from 04_smart_query import SmartQueryEngine, get_db_url_for_module

router = APIRouter(prefix="/api/bot", tags=["SmartBot"])

# ════════════════════════════════════════════════════════════════
#  مدل مکالمه
# ════════════════════════════════════════════════════════════════
class Message(BaseModel):
    role: str   # user | assistant
    content: str

class ChatRequest(BaseModel):
    message: str
    history: Optional[List[Message]] = []
    module_id: Optional[str] = None
    department_id: Optional[str] = None
    context: Optional[dict] = {}  # داده اضافی از UI

# ════════════════════════════════════════════════════════════════
#  تشخیص نوع سوال
# ════════════════════════════════════════════════════════════════
def classify_intent(message: str, llm) -> str:
    """تشخیص اینکه کاربر چه می‌خواهد"""
    keywords = {
        "report":    ["گزارش", "نمودار", "چارت", "آمار", "تعداد", "مجموع", "لیست", "نشان بده"],
        "diagnose":  ["چرا", "علت", "مشکل", "خرابی", "دلیل", "تشخیص", "بررسی کن"],
        "predict":   ["پیش‌بینی", "آینده", "احتمال", "ممکن است", "روند"],
        "suggest":   ["پیشنهاد", "چه کاری", "چه باید", "راه‌حل", "بهتر است"],
        "explain":   ["توضیح", "یعنی چه", "چیست", "چگونه"],
        "alert":     ["هشدار", "بحرانی", "فوری", "اضطراری"]
    }
    msg_lower = message.lower()
    for intent, kws in keywords.items():
        if any(kw in msg_lower for kw in kws):
            return intent
    return "report"  # پیش‌فرض

# ════════════════════════════════════════════════════════════════
#  چت‌بات اصلی
# ════════════════════════════════════════════════════════════════
@router.post("/chat")
async def smart_chat(
    req: ChatRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    llm = get_llm()
    kb  = KnowledgeBase()
    qe  = SmartQueryEngine(get_db_url_for_module(req.module_id), kb)

    intent = classify_intent(req.message, llm)
    log_action(db, user.id, f"چت [{intent}]: {req.message[:80]}", req.module_id)

    # ── گزارش و کوئری ──
    if intent in ["report", "alert"]:
        result = qe.full_answer(req.message)
        return {
            "type": "report",
            "message": result["analysis"],
            "sql": result["sql"],
            "data": result["data"][:50],
            "chart": result["chart_config"],
            "anomalies": result["anomalies"],
            "sources": result["sources"],
            "follow_ups": generate_followups(req.message, result, intent)
        }

    # ── تشخیص مشکل ──
    elif intent == "diagnose":
        entity = extract_entity(req.message, llm)
        if entity:
            diag = qe.diagnose_failure(entity)
            return {
                "type": "diagnosis",
                "message": diag["diagnosis"],
                "entity": entity,
                "failure_count": diag["failure_count"],
                "data": diag["data"],
                "follow_ups": [
                    f"هزینه خرابی‌های {entity} چقدر بوده؟",
                    f"تاریخچه PM های {entity} را نشان بده",
                    f"قطعات یدکی مورد نیاز {entity} کدامند؟"
                ]
            }
        else:
            result = qe.full_answer(req.message)
            return {"type": "report", "message": result["analysis"],
                    "data": result["data"][:50], "chart": result["chart_config"]}

    # ── پیش‌بینی ──
    elif intent == "predict":
        context_docs = kb.search(req.message, k=5)
        context = "\n".join([d.page_content for d in context_docs])
        history_text = "\n".join([f"{m.role}: {m.content}" for m in req.history[-4:]])

        predict_prompt = f"""تو یک تحلیلگر داده هستی. به فارسی پاسخ بده.

تاریخچه مکالمه:
{history_text}

دانش بیزینس:
{context}

سوال: {req.message}

پیش‌بینی خود را با ذکر دلایل و سطح اطمینان (کم/متوسط/زیاد) بنویس.
حداقل ۲ سناریو (خوش‌بینانه و بدبینانه) ارائه بده.
"""
        answer = llm.invoke(predict_prompt)
        return {
            "type": "prediction",
            "message": answer,
            "follow_ups": ["داده‌های بیشتری برای تحلیل دقیق‌تر نیاز است؟",
                          "چه اقداماتی احتمال سناریو بهتر را افزایش می‌دهد؟"]
        }

    # ── پیشنهاد ──
    elif intent == "suggest":
        context_docs = kb.search(req.message, k=6)
        context = "\n".join([d.page_content for d in context_docs])
        history_text = "\n".join([f"{m.role}: {m.content}" for m in req.history[-4:]])

        suggest_prompt = f"""تو یک مشاور صنعتی متخصص هستی. به فارسی پاسخ بده.

دانش بیزینس و استانداردها:
{context}

تاریخچه مکالمه:
{history_text}

درخواست: {req.message}

پیشنهادات خود را در قالب:
۱. اقدام فوری (این هفته)
۲. اقدام میان‌مدت (این ماه)
۳. اقدام بلندمدت (این سال)
بنویس. برای هر اقدام، دلیل و نتیجه مورد انتظار را ذکر کن.
"""
        answer = llm.invoke(suggest_prompt)
        return {
            "type": "suggestion",
            "message": answer,
            "follow_ups": ["چه منابعی برای اجرا نیاز است؟",
                          "اولویت‌بندی این اقدامات چگونه است؟"]
        }

    # ── توضیح ──
    elif intent == "explain":
        context_docs = kb.search(req.message, k=5)
        context = "\n".join([d.page_content for d in context_docs])
        explain_prompt = f"""از دانش‌نامه بیزینس پاسخ بده:

دانش‌نامه:
{context}

سوال: {req.message}

پاسخ را ساده و قابل فهم بنویس. مثال بزن.
"""
        answer = llm.invoke(explain_prompt)
        return {"type": "explanation", "message": answer, "sources": [d.metadata.get("filename","?") for d in context_docs]}

    # ── پیش‌فرض ──
    else:
        result = qe.full_answer(req.message)
        return {"type": "report", "message": result["analysis"],
                "data": result["data"][:50], "chart": result["chart_config"]}


# ════════════════════════════════════════════════════════════════
#  هشدارهای خودکار
# ════════════════════════════════════════════════════════════════
@router.get("/alerts")
async def get_alerts(
    module_id: Optional[str] = None,
    user: User = Depends(get_current_user)
):
    """بررسی خودکار شرایط هشدار در دیتابیس"""
    qe = SmartQueryEngine(get_db_url_for_module(module_id), KnowledgeBase())
    alerts = []

    alert_queries = {
        "workorder": [
            ("خرابی بحرانی", "SELECT COUNT(*) as cnt FROM work_orders WHERE priority='critical' AND status='open' AND created_date >= DATE_SUB(NOW(),INTERVAL 24 HOUR)"),
            ("دستور کار معوق", "SELECT COUNT(*) as cnt FROM work_orders WHERE due_date < NOW() AND status NOT IN ('closed','cancelled')"),
        ],
        "warehouse": [
            ("کمبود قطعه", "SELECT COUNT(*) as cnt FROM spare_parts WHERE current_stock <= reorder_point AND is_critical=1"),
        ]
    }

    queries = alert_queries.get(module_id, [])
    for label, sql in queries:
        try:
            df, _ = qe.execute_query(sql)
            count = df.iloc[0, 0] if not df.empty else 0
            if count > 0:
                alerts.append({"label": label, "count": int(count),
                               "severity": "high" if count > 5 else "medium"})
        except:
            pass

    return {"alerts": alerts, "total": len(alerts)}


# ════════════════════════════════════════════════════════════════
#  helpers
# ════════════════════════════════════════════════════════════════
def extract_entity(message: str, llm) -> Optional[str]:
    prompt = f"""از این جمله، نام تجهیز یا قطعه را استخراج کن.
فقط نام را بنویس، هیچ چیز دیگری نه. اگر نام مشخصی نیست، بنویس: نامشخص

جمله: {message}
نام تجهیز:"""
    result = llm.invoke(prompt).strip()
    return None if result == "نامشخص" or len(result) > 50 else result

def generate_followups(question: str, result: dict, intent: str) -> List[str]:
    followups = []
    if intent == "report":
        followups = [
            "این گزارش را با ماه قبل مقایسه کن",
            "علت اصلی این وضعیت چیست؟",
            "چه اقداماتی پیشنهاد می‌کنی؟"
        ]
    if result.get("anomalies") and "موردی غیرعادی" not in result["anomalies"]:
        followups.insert(0, "موارد غیرعادی را بیشتر توضیح بده")
    return followups[:3]
