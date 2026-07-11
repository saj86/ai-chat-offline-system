# ================================================================
#  05_api_endpoints.py
#  API endpoints برای چت هوشمند
#  اضافه کردن به main.py
# ================================================================

from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
import json, asyncio, os
from database import get_db, User, ActivityLog
from main import get_current_user, log_action

# ── import موتورها ──
from 03_rag_engine import KnowledgeBase, SmartAnalyst
from 04_smart_query import SmartQueryEngine

router = APIRouter(prefix="/api/chat", tags=["Chat"])

# ── singleton های موتور ──
_kb = None
_engines = {}  # key=db_url

def get_kb() -> KnowledgeBase:
    global _kb
    if not _kb:
        _kb = KnowledgeBase()
    return _kb

def get_query_engine(db_url: str) -> SmartQueryEngine:
    global _engines
    if db_url not in _engines:
        _engines[db_url] = SmartQueryEngine(db_url, get_kb())
    return _engines[db_url]


# ════════════════════════════════════════════════════════════════
#  Schemas
# ════════════════════════════════════════════════════════════════
class QueryRequest(BaseModel):
    question: str
    module_id: Optional[str] = None
    department_id: Optional[str] = None
    stream: Optional[bool] = False

class DiagnoseRequest(BaseModel):
    entity_name: str
    entity_type: Optional[str] = "قطعه"

class LearnRequest(BaseModel):
    text: str
    category: str = "business"

class UploadURLRequest(BaseModel):
    folder_path: str
    tag: str = ""


# ════════════════════════════════════════════════════════════════
#  Endpoint اصلی: سوال و تحلیل
# ════════════════════════════════════════════════════════════════
@router.post("/query")
async def smart_query(
    req: QueryRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    سوال فارسی → SQL → داده → تحلیل → پیشنهاد
    همه در یک endpoint
    """
    # دیتابیس متناسب با ماژول کاربر
    db_url = get_db_url_for_module(req.module_id)
    engine = get_query_engine(db_url)

    try:
        result = engine.full_answer(req.question)
        log_action(db, user.id, f"کوئری: {req.question[:100]}", req.module_id, req.department_id)
        return {
            "success": True,
            "sql": result["sql"],
            "data": result["data"][:100],      # حداکثر ۱۰۰ ردیف
            "total_rows": len(result["data"]),
            "summary": result["summary"],
            "analysis": result["analysis"],
            "anomalies": result["anomalies"],
            "chart": result["chart_config"],
            "sources": result["sources"]
        }
    except Exception as e:
        raise HTTPException(500, f"خطا در پردازش: {str(e)}")


# ════════════════════════════════════════════════════════════════
#  Streaming — برای CPU که کندتر است
# ════════════════════════════════════════════════════════════════
@router.post("/query/stream")
async def smart_query_stream(
    req: QueryRequest,
    user: User = Depends(get_current_user)
):
    """
    پاسخ streaming — مناسب برای CPU
    کاربر نتیجه را کم‌کم می‌بیند
    """
    db_url = get_db_url_for_module(req.module_id)
    engine = get_query_engine(db_url)

    async def generate():
        # ۱. SQL
        yield f"data: {json.dumps({'type':'status','message':'در حال تولید SQL...'}, ensure_ascii=False)}\n\n"
        sql = engine.generate_sql(req.question)
        yield f"data: {json.dumps({'type':'sql','sql':sql}, ensure_ascii=False)}\n\n"

        # ۲. اجرا
        yield f"data: {json.dumps({'type':'status','message':'در حال اجرای کوئری...'}, ensure_ascii=False)}\n\n"
        df, summary = engine.execute_query(sql)
        data = df.to_dict(orient="records")[:100] if not df.empty else []
        yield f"data: {json.dumps({'type':'data','data':data,'summary':summary,'rows':len(data)}, ensure_ascii=False)}\n\n"

        # ۳. تحلیل
        yield f"data: {json.dumps({'type':'status','message':'در حال تحلیل...'}, ensure_ascii=False)}\n\n"
        anomalies = engine.detect_anomalies(df) if not df.empty else ""
        biz_docs = engine.kb.search(req.question, k=3)
        biz_ctx  = "\n".join([d.page_content for d in biz_docs])
        chart    = engine._suggest_chart(df)

        # streaming LLM
        from langchain_community.llms import Ollama
        from dotenv import load_dotenv
        load_dotenv()

        stream_llm = Ollama(
            model=os.getenv("LLM_MODEL","qwen2.5:7b-instruct-q4_K_M"),
            base_url=os.getenv("OLLAMA_BASE_URL","http://localhost:11434"),
            num_thread=int(os.getenv("NUM_THREADS","4")),
            streaming=True
        )

        from 04_smart_query import ANALYSIS_PROMPT
        prompt = ANALYSIS_PROMPT.format(
            question=req.question, sql=sql, data_summary=summary,
            business_context=biz_ctx, anomalies=anomalies
        )

        analysis_text = ""
        async for chunk in stream_llm.astream(prompt):
            analysis_text += chunk
            yield f"data: {json.dumps({'type':'analysis_chunk','chunk':chunk}, ensure_ascii=False)}\n\n"

        yield f"data: {json.dumps({'type':'done','chart':chart,'anomalies':anomalies}, ensure_ascii=False)}\n\n"

    return StreamingResponse(generate(), media_type="text/event-stream")


# ════════════════════════════════════════════════════════════════
#  تشخیص مشکل
# ════════════════════════════════════════════════════════════════
@router.post("/diagnose")
async def diagnose(
    req: DiagnoseRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """تشخیص علت خرابی یه قطعه/تجهیز"""
    engine = get_query_engine(get_db_url_for_module(None))
    result = engine.diagnose_failure(req.entity_name, req.entity_type)
    log_action(db, user.id, f"تشخیص مشکل: {req.entity_name}")
    return result


# ════════════════════════════════════════════════════════════════
#  آموزش — افزودن دانش به سیستم
# ════════════════════════════════════════════════════════════════
@router.post("/learn/text")
async def learn_text(
    req: LearnRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """افزودن متن آموزشی مستقیم"""
    if not user.is_admin:
        raise HTTPException(403, "فقط ادمین می‌تواند آموزش دهد")
    kb = get_kb()
    count = kb.add_business_text(req.text, req.category)
    log_action(db, user.id, f"آموزش متن: {req.category}")
    return {"added_chunks": count, "message": "متن با موفقیت اضافه شد"}


@router.post("/learn/folder")
async def learn_folder(
    req: UploadURLRequest,
    background_tasks: BackgroundTasks,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """بارگذاری پوشه PDF/Word در پس‌زمینه"""
    if not user.is_admin:
        raise HTTPException(403, "فقط ادمین می‌تواند آموزش دهد")

    def do_learn():
        kb = get_kb()
        kb.add_folder(req.folder_path, req.tag)

    background_tasks.add_task(do_learn)
    log_action(db, user.id, f"آموزش پوشه: {req.folder_path}")
    return {"message": "بارگذاری در پس‌زمینه شروع شد", "folder": req.folder_path}


@router.get("/learn/status")
async def learn_status(user: User = Depends(get_current_user)):
    """وضعیت دانش‌نامه"""
    kb = get_kb()
    return {
        "total_chunks": kb.count(),
        "status": "آماده" if kb.count() > 0 else "خالی — لطفاً آموزش دهید"
    }


# ════════════════════════════════════════════════════════════════
#  پیشنهادات خودکار
# ════════════════════════════════════════════════════════════════
@router.get("/suggestions")
async def get_suggestions(
    module_id: Optional[str] = None,
    user: User = Depends(get_current_user)
):
    """پیشنهاد سوالات بر اساس ماژول"""
    suggestions_map = {
        "workorder": [
            "خرابی‌های تکراری این ماه کدامند؟",
            "کدام تجهیز بیشترین دستور کار را داشته؟",
            "میانگین زمان رفع خرابی چقدر است؟",
            "دستورکارهای معوق بیش از ۷۲ ساعت کدامند؟"
        ],
        "warehouse": [
            "قطعات یدکی بحرانی که موجودی آن‌ها صفر است؟",
            "مصرف قطعات این ماه در مقایسه با ماه قبل؟",
            "کالاهایی که بیش از ۹۰ روز تحرکی نداشته‌اند؟"
        ],
        "production": [
            "بازده هر خط تولید این هفته؟",
            "دلایل اصلی توقفات تولید؟",
            "روند نرخ ضایعات ۳ ماه اخیر؟"
        ],
        "finance": [
            "هزینه نگهداری هر تجهیز در سال جاری؟",
            "بیشترین هزینه‌های جاری کدامند؟"
        ]
    }
    return suggestions_map.get(module_id, list(suggestions_map.values())[0])


# ── helper ──
def get_db_url_for_module(module_id: str) -> str:
    """دیتابیس متناسب با ماژول"""
    module_dbs = {
        "workorder":  os.getenv("DB_WORKORDER",  os.getenv("DB_URL", "sqlite:///./ai_chat.db")),
        "warehouse":  os.getenv("DB_WAREHOUSE",  os.getenv("DB_URL", "sqlite:///./ai_chat.db")),
        "production": os.getenv("DB_PRODUCTION", os.getenv("DB_URL", "sqlite:///./ai_chat.db")),
        "finance":    os.getenv("DB_FINANCE",    os.getenv("DB_URL", "sqlite:///./ai_chat.db")),
        "hr":         os.getenv("DB_HR",         os.getenv("DB_URL", "sqlite:///./ai_chat.db")),
    }
    return module_dbs.get(module_id, os.getenv("DB_URL", "sqlite:///./ai_chat.db"))
