# ================================================================
#  03_rag_engine.py
#  موتور RAG — یادگیری از PDF، Excel، Word، متن فارسی
#  + اتصال به دیتابیس برای تحلیل هوشمند
# ================================================================

from langchain_community.embeddings import OllamaEmbeddings
from langchain_community.llms import Ollama
from langchain_community.vectorstores import Chroma
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain.schema import Document
from langchain.chains import RetrievalQA
from langchain.prompts import PromptTemplate
import fitz          # PyMuPDF برای PDF
import docx          # python-docx
import pandas as pd
import os, json, re
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

LLM_MODEL   = os.getenv("LLM_MODEL",   "qwen2.5:7b-instruct-q4_K_M")
EMBED_MODEL = os.getenv("EMBED_MODEL",  "nomic-embed-text")
OLLAMA_URL  = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
CHROMA_PATH = os.getenv("CHROMA_PATH",  "./chroma_data")
CPU_ONLY    = os.getenv("CPU_ONLY", "false").lower() == "true"
NUM_THREADS = int(os.getenv("NUM_THREADS", "4"))


# ════════════════════════════════════════════════════════════════
#  تنظیمات مدل برای CPU یا GPU
# ════════════════════════════════════════════════════════════════
def get_llm(streaming=False):
    """مدل زبانی — بهینه برای CPU یا GPU"""
    options = {
        "temperature": 0.1,        # کم = دقیق‌تر برای داده
        "num_ctx": 4096,
        "num_predict": 1024,
    }
    if CPU_ONLY:
        options.update({
            "num_thread": NUM_THREADS,
            "num_gpu": 0,
            "num_batch": 128,      # کوچک‌تر = RAM کمتر
        })
    return Ollama(
        model=LLM_MODEL,
        base_url=OLLAMA_URL,
        **options
    )

def get_embeddings():
    """مدل Embedding"""
    return OllamaEmbeddings(
        model=EMBED_MODEL,
        base_url=OLLAMA_URL
    )


# ════════════════════════════════════════════════════════════════
#  خواندن فایل‌های مختلف
# ════════════════════════════════════════════════════════════════
def read_pdf(path: str) -> list[Document]:
    """خواندن PDF فارسی"""
    docs = []
    pdf = fitz.open(path)
    for i, page in enumerate(pdf):
        text = page.get_text("text")
        if len(text.strip()) < 50:
            continue
        # پاک‌سازی متن فارسی
        text = clean_farsi(text)
        docs.append(Document(
            page_content=text,
            metadata={
                "source": path,
                "page": i + 1,
                "type": "pdf",
                "filename": Path(path).name
            }
        ))
    pdf.close()
    return docs

def read_word(path: str) -> list[Document]:
    """خواندن Word"""
    doc = docx.Document(path)
    text = "\n".join([p.text for p in doc.paragraphs if p.text.strip()])
    text = clean_farsi(text)
    return [Document(
        page_content=text,
        metadata={"source": path, "type": "word", "filename": Path(path).name}
    )]

def read_excel(path: str) -> list[Document]:
    """خواندن Excel — تبدیل به متن توصیفی"""
    docs = []
    xl = pd.ExcelFile(path)
    for sheet in xl.sheet_names:
        df = pd.read_excel(path, sheet_name=sheet)
        # تبدیل هر شیت به متن
        text = f"شیت: {sheet}\nستون‌ها: {', '.join(df.columns.tolist())}\n\n"
        text += df.to_string(index=False, max_rows=100)
        docs.append(Document(
            page_content=text,
            metadata={"source": path, "sheet": sheet, "type": "excel"}
        ))
    return docs

def read_text(path: str) -> list[Document]:
    """خواندن فایل متنی"""
    with open(path, 'r', encoding='utf-8') as f:
        text = f.read()
    return [Document(
        page_content=clean_farsi(text),
        metadata={"source": path, "type": "text"}
    )]

def clean_farsi(text: str) -> str:
    """پاک‌سازی و نرمال‌سازی متن فارسی"""
    # حذف کاراکترهای اضافه
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r' {2,}', ' ', text)
    # نرمال‌سازی اعداد فارسی به انگلیسی
    fa_nums = '۰۱۲۳۴۵۶۷۸۹'
    en_nums = '0123456789'
    for fa, en in zip(fa_nums, en_nums):
        text = text.replace(fa, en)
    return text.strip()

def load_documents(folder: str) -> list[Document]:
    """بارگذاری همه فایل‌ها از یه پوشه"""
    docs = []
    folder = Path(folder)
    if not folder.exists():
        folder.mkdir(parents=True)
        return docs

    for file in folder.rglob("*"):
        ext = file.suffix.lower()
        try:
            if ext == ".pdf":
                docs.extend(read_pdf(str(file)))
            elif ext in [".docx", ".doc"]:
                docs.extend(read_word(str(file)))
            elif ext in [".xlsx", ".xls"]:
                docs.extend(read_excel(str(file)))
            elif ext in [".txt", ".md"]:
                docs.extend(read_text(str(file)))
            print(f"  ✅ {file.name} ({len(docs)} سند)")
        except Exception as e:
            print(f"  ❌ {file.name}: {e}")
    return docs


# ════════════════════════════════════════════════════════════════
#  ساخت و مدیریت Vector Store
# ════════════════════════════════════════════════════════════════
class KnowledgeBase:
    def __init__(self, collection_name: str = "business_knowledge"):
        self.collection = collection_name
        self.embeddings = get_embeddings()
        self.splitter = RecursiveCharacterTextSplitter(
            chunk_size=800,
            chunk_overlap=100,
            separators=["\n\n", "\n", ".", "،", " "]
        )
        self._db = None

    def _get_db(self):
        if not self._db:
            self._db = Chroma(
                collection_name=self.collection,
                embedding_function=self.embeddings,
                persist_directory=CHROMA_PATH
            )
        return self._db

    def add_documents(self, docs: list[Document], source_tag: str = ""):
        """اضافه کردن اسناد به دانش‌نامه"""
        if not docs:
            return 0
        chunks = self.splitter.split_documents(docs)
        if source_tag:
            for c in chunks:
                c.metadata["tag"] = source_tag
        db = self._get_db()
        db.add_documents(chunks)
        print(f"  ✅ {len(chunks)} تکه اضافه شد")
        return len(chunks)

    def add_folder(self, folder: str, tag: str = ""):
        """بارگذاری کل پوشه"""
        print(f"📂 بارگذاری پوشه: {folder}")
        docs = load_documents(folder)
        return self.add_documents(docs, tag)

    def add_business_text(self, text: str, category: str = "business"):
        """اضافه کردن متن بیزینس مستقیم"""
        doc = Document(
            page_content=clean_farsi(text),
            metadata={"type": "business_rule", "category": category}
        )
        return self.add_documents([doc], category)

    def search(self, query: str, k: int = 5, filter_tag: str = None):
        """جستجوی معنایی"""
        db = self._get_db()
        kwargs = {"k": k}
        if filter_tag:
            kwargs["filter"] = {"tag": filter_tag}
        return db.similarity_search(query, **kwargs)

    def get_retriever(self, k: int = 4):
        return self._get_db().as_retriever(search_kwargs={"k": k})

    def count(self):
        try:
            return self._get_db()._collection.count()
        except:
            return 0


# ════════════════════════════════════════════════════════════════
#  موتور تحلیل هوشمند
# ════════════════════════════════════════════════════════════════

# Prompt اصلی — فارسی + تحلیلی + پیشنهادی
ANALYST_PROMPT = PromptTemplate(
    input_variables=["context", "question", "db_result"],
    template="""تو یک دستیار تحلیل داده هوشمند هستی که به فارسی پاسخ می‌دهی.

## دانش‌نامه بیزینس (اطلاعات آموزشی):
{context}

## نتیجه کوئری دیتابیس:
{db_result}

## سوال کاربر:
{question}

## راهنمای پاسخ:
1. **تحلیل داده**: نتایج را به صورت واضح و ساده توضیح بده
2. **الگوها و روندها**: اگر الگویی مشخص است، آن را بیان کن
3. **مشکلات احتمالی**: اگر عدد یا وضعیتی غیرعادی است، هشدار بده
4. **پیشنهادات**: حداقل ۲-۳ اقدام عملی پیشنهاد بده
5. **ایده‌های پیشگیرانه**: برای جلوگیری از مشکلات آینده پیشنهاد بده

پاسخ را کوتاه، واضح و کاربردی بنویس. از اعداد و آمار استفاده کن.
"""
)


class SmartAnalyst:
    """موتور تحلیل هوشمند — ترکیب RAG + دیتابیس"""

    def __init__(self, kb: KnowledgeBase):
        self.kb = kb
        self.llm = get_llm()

    def analyze(self, question: str, db_data: dict = None) -> dict:
        """
        تحلیل هوشمند سوال با ترکیب:
        - دانش بیزینس (از PDF/Word/...)
        - داده دیتابیس
        """
        # جستجو در دانش‌نامه
        context_docs = self.kb.search(question, k=4)
        context = "\n\n".join([d.page_content for d in context_docs])

        # آماده‌سازی داده دیتابیس
        db_text = "داده‌ای از دیتابیس دریافت نشد"
        if db_data:
            if isinstance(db_data, dict):
                db_text = json.dumps(db_data, ensure_ascii=False, indent=2)
            elif isinstance(db_data, list):
                db_text = "\n".join([str(row) for row in db_data[:20]])
            else:
                db_text = str(db_data)

        # تولید پاسخ
        prompt = ANALYST_PROMPT.format(
            context=context or "اطلاعات بیزینس در دانش‌نامه موجود نیست",
            question=question,
            db_result=db_text
        )

        response = self.llm.invoke(prompt)

        return {
            "answer": response,
            "sources": [
                {"file": d.metadata.get("filename", d.metadata.get("source", "?")),
                 "page": d.metadata.get("page"),
                 "type": d.metadata.get("type")}
                for d in context_docs
            ],
            "context_found": len(context_docs) > 0
        }

    def diagnose_problem(self, entity: str, data: list[dict]) -> str:
        """
        تشخیص مشکل — مثلاً خرابی زیاد یه قطعه
        entity: نام قطعه/ماشین/...
        data: تاریخچه خرابی‌ها
        """
        # ساخت خلاصه آماری
        if not data:
            return "داده‌ای برای تحلیل وجود ندارد"

        df = pd.DataFrame(data)
        summary = f"""
تحلیل مشکل: {entity}
تعداد رویداد: {len(data)}
دوره: {df.get('date', pd.Series()).min()} تا {df.get('date', pd.Series()).max()}
"""
        # اضافه کردن ستون‌های موجود
        for col in df.columns:
            if df[col].dtype in ['int64', 'float64']:
                summary += f"{col}: میانگین={df[col].mean():.1f}, بیشینه={df[col].max()}\n"

        context_docs = self.kb.search(f"خرابی {entity} علت مشکل", k=5)
        context = "\n\n".join([d.page_content for d in context_docs])

        diag_prompt = f"""تو یک متخصص تشخیص مشکل هستی. به فارسی پاسخ بده.

## اطلاعات از دانش‌نامه:
{context or "اطلاعات خاصی یافت نشد"}

## خلاصه آماری مشکل:
{summary}

## داده خام (۱۰ رکورد اول):
{json.dumps(data[:10], ensure_ascii=False, indent=2)}

لطفاً:
1. **علت‌های احتمالی** این خرابی‌ها را لیست کن
2. **الگوی زمانی** را بررسی کن (روز، شیف، فصل)
3. **توصیه‌های فنی** برای رفع مشکل بده
4. **اقدام پیشگیرانه** پیشنهاد بده
5. اگر وضعیت **بحرانی** است، هشدار بده
"""
        return self.llm.invoke(diag_prompt)


# ════════════════════════════════════════════════════════════════
#  نمونه استفاده
# ════════════════════════════════════════════════════════════════
if __name__ == "__main__":
    print("🚀 شروع سیستم RAG...")

    kb = KnowledgeBase()
    print(f"📚 تعداد اسناد موجود: {kb.count()}")

    # بارگذاری اسناد
    kb.add_folder("./knowledge/business",  tag="business")
    kb.add_folder("./knowledge/technical", tag="technical")
    kb.add_folder("./knowledge/farsi_pdfs", tag="farsi")

    # اضافه کردن قوانین بیزینس مستقیم
    kb.add_business_text("""
    تعریف خرابی بحرانی: هر خرابی که خط تولید را بیش از ۴ ساعت متوقف کند
    تعریف PM: بازرسی پیشگیرانه که هر ۳۰۰ ساعت کارکرد انجام می‌شود
    میانگین MTBF قابل قبول برای پمپ‌ها: بیش از ۱۰۰۰ ساعت
    آستانه هشدار دمای موتور: بالای ۸۵ درجه سانتیگراد
    """, category="maintenance_rules")

    analyst = SmartAnalyst(kb)

    # نمونه تحلیل
    result = analyst.analyze(
        question="چرا پمپ شماره ۳ این ماه ۵ بار خراب شده؟",
        db_data=[
            {"date": "1403/04/01", "pump": "P-003", "failure_type": "سیل مکانیکی", "hours": 2},
            {"date": "1403/04/08", "pump": "P-003", "failure_type": "سیل مکانیکی", "hours": 3},
            {"date": "1403/04/15", "pump": "P-003", "failure_type": "بیرینگ", "hours": 5},
        ]
    )
    print("\n📊 نتیجه تحلیل:")
    print(result["answer"])
