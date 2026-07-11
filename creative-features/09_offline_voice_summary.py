# ================================================================
#  ۹. خلاصه صوتی روزانه (Daily Voice Briefing) — آفلاین کامل
#
#  ایده: هر صبح، قبل از شیفت، یک فایل صوتی ۲ دقیقه‌ای
#  خلاصه وضعیت دیشب/شیفت قبل تولید می‌شود
#  مدیر یا سرپرست در راه رفتن به محل کار گوش می‌دهد
#  (مثل پادکست روزانه شخصی‌سازی‌شده برای کارخانه)
# ================================================================

from fastapi import APIRouter
from fastapi.responses import FileResponse
import subprocess, tempfile, os
from 03_rag_engine import get_llm, KnowledgeBase
from 04_smart_query import SmartQueryEngine, get_db_url_for_module

router = APIRouter(prefix="/api/briefing", tags=["Daily Voice Briefing"])

@router.get("/generate/{module_id}")
async def generate_daily_briefing(module_id: str = "production"):
    """
    تولید خلاصه صوتی روزانه — کاملاً آفلاین
    از LLM برای متن + Piper TTS برای صدا استفاده می‌کند
    """
    qe = SmartQueryEngine(get_db_url_for_module(module_id), KnowledgeBase())
    llm = get_llm()

    # جمع‌آوری مهم‌ترین رویدادهای ۲۴ ساعت اخیر
    queries = {
        "تولید": "SELECT SUM(produced_qty) as total, SUM(rejected_qty) as rejected FROM production_log WHERE production_date >= DATE_SUB(NOW(), INTERVAL 1 DAY)",
        "خرابی": "SELECT COUNT(*) as cnt FROM work_orders WHERE created_date >= DATE_SUB(NOW(), INTERVAL 1 DAY)",
        "بحرانی": "SELECT equipment_name FROM work_orders WHERE priority='critical' AND created_date >= DATE_SUB(NOW(), INTERVAL 1 DAY)"
    }
    data_summary = {}
    for label, sql in queries.items():
        try:
            df, _ = qe.execute_query(sql)
            data_summary[label] = df.to_dict(orient="records")
        except:
            data_summary[label] = []

    # تولید متن خلاصه با لحن گفتاری طبیعی (نه نوشتاری)
    script_prompt = f"""یک خلاصه صوتی کوتاه (حداکثر ۱۵۰ کلمه) برای شروع شیفت بنویس.
لحن باید گفتاری، دوستانه و مستقیم باشد — انگار داری با صدای بلند برای یک نفر تعریف می‌کنی.
از "سلام، صبح بخیر" شروع کن.

داده‌های ۲۴ ساعت اخیر:
{data_summary}

فقط متنی که باید خوانده شود را بنویس، بدون هدر یا عنوان."""

    script_text = llm.invoke(script_prompt)

    # تبدیل به صدا با Piper (آفلاین)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as out:
        out_path = out.name

    try:
        subprocess.run([
            "piper",
            "--model", "./tts-models/fa_IR-amir-medium.onnx",
            "--output_file", out_path
        ], input=script_text.encode(), check=True, timeout=30)

        return FileResponse(
            out_path, media_type="audio/wav",
            filename=f"briefing_{module_id}.wav",
            headers={"X-Script-Text": script_text[:200]}
        )
    except Exception as e:
        return {"script_text": script_text, "audio_error": str(e),
                "note": "نصب piper-tts برای تولید فایل صوتی لازم است"}


@router.get("/text/{module_id}")
async def get_briefing_text_only(module_id: str = "production"):
    """فقط متن خلاصه — بدون نیاز به TTS"""
    qe = SmartQueryEngine(get_db_url_for_module(module_id), KnowledgeBase())
    llm = get_llm()

    sql = "SELECT SUM(produced_qty) as total, SUM(rejected_qty) as rejected FROM production_log WHERE production_date >= DATE_SUB(NOW(), INTERVAL 1 DAY)"
    df, _ = qe.execute_query(sql)
    data = df.to_dict(orient="records")

    script = llm.invoke(f"""خلاصه صبحگاهی کوتاه (۳-۴ جمله) از این داده بنویس، لحن دوستانه:
{data}""")
    return {"text": script, "module": module_id}
