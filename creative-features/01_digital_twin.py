# ================================================================
#  ۱. Digital Twin — شبیه‌سازی تجهیزات قبل از خرابی
#
#  ایده: هر تجهیز یک «کلون دیجیتال» دارد که داده‌های
#  سنسورها را real-time می‌گیرد و پیش‌بینی می‌کند
#  چه وقت خراب می‌شود — قبل از وقوع
# ================================================================

from fastapi import APIRouter, WebSocket
from langchain_community.llms import Ollama
import json, asyncio, random
from datetime import datetime
from 03_rag_engine import KnowledgeBase, get_llm

router = APIRouter(prefix="/api/twin", tags=["Digital Twin"])

# ── شبیه‌ساز سنسور (در واقعیت از PLC/SCADA می‌خواند) ──
def read_sensor(equipment_id: str) -> dict:
    """خواندن داده سنسور — در واقعیت از OPC-UA یا MQTT"""
    # شبیه‌سازی داده واقعی
    base = {
        "temperature": 65 + random.uniform(-5, 15),
        "vibration":   2.1 + random.uniform(-0.5, 2.0),
        "pressure":    4.2 + random.uniform(-0.3, 0.8),
        "current":     18.5 + random.uniform(-1, 3),
        "rpm":         1480 + random.uniform(-20, 20),
        "timestamp":   datetime.now().isoformat()
    }
    return base

# ── محاسبه Health Score ──
def calc_health(sensors: dict, thresholds: dict) -> dict:
    score = 100.0
    warnings = []

    checks = [
        ("temperature", 75, 85, "دمای بالا"),
        ("vibration",   3.5, 5.0, "ارتعاش بالا"),
        ("pressure",    4.8, 5.5, "فشار بالا"),
        ("current",     20,  23,  "جریان بالا"),
    ]
    for key, warn_thr, crit_thr, label in checks:
        val = sensors.get(key, 0)
        if val > crit_thr:
            score -= 30
            warnings.append({"level": "critical", "msg": f"{label}: {val:.1f}"})
        elif val > warn_thr:
            score -= 15
            warnings.append({"level": "warning",  "msg": f"{label}: {val:.1f}"})

    return {
        "score": max(0, score),
        "status": "critical" if score < 50 else "warning" if score < 75 else "healthy",
        "warnings": warnings
    }

# ── پیش‌بینی زمان خرابی با AI ──
async def predict_failure(equipment_id: str, history: list[dict]) -> str:
    llm = get_llm()
    kb  = KnowledgeBase()

    # میانگین ۱۰ داده آخر
    if len(history) < 3:
        return "داده کافی برای پیش‌بینی موجود نیست"

    avg = {k: sum(d[k] for d in history[-10:]) / min(10, len(history))
           for k in ["temperature","vibration","pressure","current"]}

    trend = {k: history[-1][k] - history[0][k] for k in avg}

    context_docs = kb.search(f"خرابی دما ارتعاش فشار {equipment_id}", k=4)
    context = "\n".join([d.page_content for d in context_docs])

    prompt = f"""تو یک متخصص نگهداری پیش‌بینانه هستی. به فارسی پاسخ بده.

دانش فنی:
{context}

داده‌های فعلی تجهیز {equipment_id}:
- دمای میانگین: {avg['temperature']:.1f}°C (روند: {trend['temperature']:+.1f})
- ارتعاش میانگین: {avg['vibration']:.2f} mm/s (روند: {trend['vibration']:+.2f})
- فشار میانگین: {avg['pressure']:.1f} bar (روند: {trend['pressure']:+.1f})
- جریان میانگین: {avg['current']:.1f} A (روند: {trend['current']:+.1f})

۱. احتمال خرابی در ۷۲ ساعت آینده چقدر است؟ (کم/متوسط/زیاد)
۲. کدام قطعه احتمالاً خراب می‌شود؟
۳. چه اقدامی فوری توصیه می‌کنی؟
پاسخ کوتاه و عملی بده.
"""
    return llm.invoke(prompt)


# ── WebSocket — داده real-time ──
@router.websocket("/ws/{equipment_id}")
async def twin_stream(ws: WebSocket, equipment_id: str):
    """
    کلاینت با WebSocket وصل می‌شود
    هر ۵ ثانیه داده سنسور + health score دریافت می‌کند
    """
    await ws.accept()
    history = []
    thresholds = {}

    try:
        while True:
            sensors = read_sensor(equipment_id)
            history.append(sensors)
            if len(history) > 100:
                history.pop(0)

            health = calc_health(sensors, thresholds)

            # هر ۲۰ داده یک‌بار پیش‌بینی AI
            prediction = None
            if len(history) % 20 == 0:
                prediction = await predict_failure(equipment_id, history)

            await ws.send_json({
                "equipment_id": equipment_id,
                "sensors": sensors,
                "health": health,
                "prediction": prediction,
                "history_count": len(history)
            })
            await asyncio.sleep(5)
    except:
        await ws.close()


@router.get("/status/{equipment_id}")
async def get_status(equipment_id: str):
    """وضعیت لحظه‌ای تجهیز"""
    sensors = read_sensor(equipment_id)
    health  = calc_health(sensors, {})
    return {"equipment_id": equipment_id, "sensors": sensors, "health": health}
