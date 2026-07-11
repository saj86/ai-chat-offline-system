# ================================================================
#  ۷. مترجم آفلاین دو-زبانه برای اسناد چندملیتی
#
#  ایده: اگر تجهیزات خارجی دارید (آلمانی، چینی، انگلیسی)
#  این ماژول مستندات را آفلاین به فارسی ترجمه و در نالج اضافه می‌کند
#  از مدل‌های ترجمه محلی استفاده می‌کند (بدون اینترنت)
# ================================================================

from fastapi import APIRouter, UploadFile, File
from 03_rag_engine import get_llm, KnowledgeBase, read_pdf, clean_farsi
import os

router = APIRouter(prefix="/api/translate", tags=["Offline Translator"])

# از همان LLM محلی برای ترجمه استفاده می‌کنیم (نیازی به مدل جدا نیست)
TRANSLATE_PROMPT = """متن زیر را از {source_lang} به فارسی روان و فنی ترجمه کن.
اصطلاحات فنی صنعتی را دقیق ترجمه کن، نه تحت‌اللفظی.

متن اصلی:
{text}

ترجمه فارسی:"""

@router.post("/document")
async def translate_and_learn(
    file: UploadFile = File(...),
    source_lang: str = "انگلیسی",
    add_to_knowledge: bool = True
):
    """
    آپلود سند خارجی → ترجمه آفلاین → افزودن خودکار به نالج
    """
    import tempfile
    content = await file.read()

    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    docs = read_pdf(tmp_path) if file.filename.endswith(".pdf") else []
    llm = get_llm()

    translated_chunks = []
    for doc in docs[:50]:  # محدودیت برای جلوگیری از کندی زیاد
        prompt = TRANSLATE_PROMPT.format(source_lang=source_lang, text=doc.page_content[:1500])
        translation = llm.invoke(prompt)
        translated_chunks.append({
            "original_page": doc.metadata.get("page"),
            "translation": clean_farsi(translation)
        })

    if add_to_knowledge:
        kb = KnowledgeBase()
        full_text = "\n\n".join([c["translation"] for c in translated_chunks])
        kb.add_business_text(full_text, category=f"translated_{file.filename}")

    os.unlink(tmp_path)
    return {
        "filename": file.filename,
        "pages_translated": len(translated_chunks),
        "added_to_knowledge": add_to_knowledge,
        "preview": translated_chunks[0]["translation"][:300] if translated_chunks else ""
    }
