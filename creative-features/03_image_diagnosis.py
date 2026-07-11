# ================================================================
#  ۳. تشخیص عیب از تصویر
#
#  کاربر عکسی از قطعه می‌فرستد
#  AI (LLaVA آفلاین) عیب را تشخیص می‌دهد
#  + با دانش‌نامه فنی مقایسه می‌کند
# ================================================================

from fastapi import APIRouter, UploadFile, File
import base64, httpx, os
from 03_rag_engine import KnowledgeBase, get_llm

router = APIRouter(prefix="/api/vision", tags=["Vision"])

OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# ── دانلود مدل: ollama pull llava:7b ──

@router.post("/diagnose")
async def diagnose_from_image(
    image: UploadFile = File(...),
    equipment_type: str = "قطعه صنعتی",
    description: str = ""
):
    """
    عکس قطعه → تشخیص عیب
    مدل: LLaVA (آفلاین، روی CPU هم کار می‌کند)
    """
    img_bytes = await image.read()
    img_b64   = base64.b64encode(img_bytes).decode()

    # ۱. توصیف تصویر با LLaVA
    async with httpx.AsyncClient(timeout=120) as client:
        resp = await client.post(
            f"{OLLAMA_URL}/api/generate",
            json={
                "model": "llava:7b",
                "prompt": f"""این تصویر یک {equipment_type} است. {description}
لطفاً:
۱. آنچه در تصویر می‌بینی را توصیف کن
۲. هر گونه عیب، آسیب، یا ناهنجاری مشهود را ذکر کن
۳. شدت مشکل را ارزیابی کن (خفیف/متوسط/شدید)
به فارسی پاسخ بده.""",
                "images": [img_b64],
                "stream": False
            }
        )

    vision_result = resp.json().get("response", "تشخیص ممکن نشد")

    # ۲. جستجو در دانش‌نامه فنی
    kb   = KnowledgeBase()
    docs = kb.search(f"عیب {equipment_type} {vision_result[:100]}", k=4)
    context = "\n".join([d.page_content for d in docs])

    # ۳. تحلیل نهایی با LLM
    llm = get_llm()
    analysis = llm.invoke(f"""تو متخصص تشخیص عیب تجهیزات صنعتی هستی.

مشاهدات از تصویر:
{vision_result}

دانش فنی مرتبط:
{context or "اطلاعات فنی موجود نیست"}

لطفاً:
۱. عیب اصلی را نام ببر
۲. علت احتمالی را بگو
۳. اقدام فوری را پیشنهاد بده
۴. آیا تجهیز قابل استفاده است؟

پاسخ کوتاه و عملی به فارسی.""")

    return {
        "vision_description": vision_result,
        "analysis": analysis,
        "technical_sources": [d.metadata.get("filename", "?") for d in docs],
        "equipment_type": equipment_type
    }
