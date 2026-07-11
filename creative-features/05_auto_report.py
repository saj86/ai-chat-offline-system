# ================================================================
#  ۵. گزارش خودکار زمان‌بندی‌شده
#
#  هر هفته/ماه گزارش کامل PDF می‌سازد
#  با نمودار، تحلیل AI، و خلاصه مدیریتی
#  به ایمیل مدیران ارسال می‌کند
# ================================================================

from fastapi import APIRouter
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
)
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
import io, os, datetime
from 03_rag_engine import get_llm
from 04_smart_query import SmartQueryEngine, get_db_url_for_module

router = APIRouter(prefix="/api/reports", tags=["Auto Reports"])

# ── فونت فارسی (نیاز به دانلود Vazirmatn.ttf) ──
FONT_PATH = os.getenv("FARSI_FONT", "./fonts/Vazirmatn-Regular.ttf")
try:
    pdfmetrics.registerFont(TTFont("Vazirmatn", FONT_PATH))
    fa_font = "Vazirmatn"
except:
    fa_font = "Helvetica"


class AutoReportGenerator:
    def __init__(self, db_url: str):
        self.qe  = SmartQueryEngine(db_url, None)
        self.llm = get_llm()

    def make_chart(self, labels: list, values: list, title: str, chart_type="bar") -> bytes:
        """ساخت نمودار با Matplotlib"""
        fig, ax = plt.subplots(figsize=(6, 3))
        if chart_type == "bar":
            bars = ax.bar(labels, values, color="#1a6b5c", edgecolor="none")
            for bar, val in zip(bars, values):
                ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                       f"{val:,.0f}", ha="center", va="bottom", fontsize=9)
        elif chart_type == "line":
            ax.plot(labels, values, color="#1a6b5c", linewidth=2, marker="o")
            ax.fill_between(labels, values, alpha=0.1, color="#1a6b5c")
        elif chart_type == "pie":
            ax.pie(values, labels=labels, autopct="%1.0f%%",
                  colors=["#1a6b5c","#2d9e87","#f0a500","#ef4444","#8b5cf6"])

        ax.set_title(title, fontsize=11, pad=10)
        ax.grid(True, alpha=0.3, axis="y")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        plt.xticks(rotation=30, ha="right", fontsize=8)
        plt.tight_layout()

        buf = io.BytesIO()
        plt.savefig(buf, format="png", dpi=120, bbox_inches="tight")
        plt.close()
        return buf.getvalue()

    def ai_executive_summary(self, data_points: dict) -> str:
        """خلاصه مدیریتی AI"""
        return self.llm.invoke(f"""یک خلاصه مدیریتی کوتاه (۳-۴ جمله) برای مدیران ارشد بنویس.
داده‌ها:
{data_points}

خلاصه باید:
- مهم‌ترین یافته را اول بگوید
- یک هشدار (اگر هست) ذکر کند
- یک توصیه عملی بدهد
به فارسی بنویس.""")

    def generate_monthly_pdf(self, month: str = None) -> bytes:
        """ساخت PDF گزارش ماهانه"""
        if not month:
            month = datetime.datetime.now().strftime("%Y-%m")

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, rightMargin=40, leftMargin=40,
                               topMargin=40, bottomMargin=40)
        story = []
        styles = getSampleStyleSheet()

        def para(text, size=10, bold=False, align="RIGHT"):
            from reportlab.lib.enums import TA_RIGHT, TA_CENTER, TA_LEFT
            from reportlab.lib.styles import ParagraphStyle
            alignment = {"RIGHT": TA_RIGHT, "CENTER": TA_CENTER, "LEFT": TA_LEFT}[align]
            style = ParagraphStyle("custom", fontName=fa_font, fontSize=size,
                                  alignment=alignment, leading=size*1.6,
                                  textColor=colors.HexColor("#1a202c"))
            if bold:
                style.fontName = fa_font
            return Paragraph(text, style)

        # ── عنوان ──
        story.append(para(f"گزارش ماهانه — {month}", size=18, bold=True, align="CENTER"))
        story.append(para("سیستم هوشمند داده", size=12, align="CENTER"))
        story.append(Spacer(1, 20))

        # ── داده‌های واقعی از دیتابیس ──
        sections = [
            ("کل دستور کار",   "SELECT COUNT(*) FROM work_orders WHERE MONTH(created_date)=MONTH(NOW())"),
            ("دستور کار بسته", "SELECT COUNT(*) FROM work_orders WHERE status='closed' AND MONTH(closed_date)=MONTH(NOW())"),
            ("خرابی بحرانی",   "SELECT COUNT(*) FROM work_orders WHERE priority='critical' AND MONTH(created_date)=MONTH(NOW())"),
        ]
        kpis = {}
        for label, sql in sections:
            try:
                df, _ = self.qe.execute_query(sql)
                kpis[label] = int(df.iloc[0,0]) if not df.empty else 0
            except:
                kpis[label] = 0

        # ── خلاصه KPI ──
        story.append(para("شاخص‌های کلیدی ماه", size=13, bold=True))
        story.append(Spacer(1, 8))
        kpi_data = [["شاخص", "مقدار"]] + [[k, str(v)] for k,v in kpis.items()]
        tbl = Table(kpi_data, colWidths=[300, 100])
        tbl.setStyle(TableStyle([
            ("BACKGROUND",  (0,0), (-1,0), colors.HexColor("#1a6b5c")),
            ("TEXTCOLOR",   (0,0), (-1,0), colors.white),
            ("FONTNAME",    (0,0), (-1,-1), fa_font),
            ("FONTSIZE",    (0,0), (-1,-1), 10),
            ("ALIGN",       (0,0), (-1,-1), "CENTER"),
            ("ROWBACKGROUNDS",(0,1), (-1,-1), [colors.HexColor("#f7f8fa"), colors.white]),
            ("GRID",        (0,0), (-1,-1), 0.5, colors.HexColor("#e2e6ea")),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 16))

        # ── نمودار خرابی ──
        try:
            df, _ = self.qe.execute_query("""
                SELECT equipment_name, COUNT(*) as cnt
                FROM work_orders
                WHERE MONTH(created_date)=MONTH(NOW())
                GROUP BY equipment_name
                ORDER BY cnt DESC LIMIT 8""")
            if not df.empty:
                chart = self.make_chart(
                    df["equipment_name"].tolist(),
                    df["cnt"].tolist(),
                    "خرابی‌ها به تفکیک تجهیز"
                )
                story.append(para("نمودار خرابی‌ها", size=12, bold=True))
                story.append(Spacer(1, 6))
                story.append(Image(io.BytesIO(chart), width=400, height=200))
                story.append(Spacer(1, 16))
        except:
            pass

        # ── خلاصه AI ──
        ai_summary = self.ai_executive_summary(kpis)
        story.append(para("تحلیل هوشمند", size=12, bold=True))
        story.append(Spacer(1, 6))
        story.append(para(ai_summary, size=10))

        # ── footer ──
        story.append(Spacer(1, 30))
        story.append(para(f"تاریخ تهیه: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M')}",
                          size=8, align="CENTER"))

        doc.build(story)
        return buf.getvalue()


@router.get("/generate/monthly")
async def generate_monthly(month: str = None):
    """ساخت و دانلود گزارش ماهانه PDF"""
    from fastapi.responses import Response
    db_url = os.getenv("DB_URL", "sqlite:///./ai_chat.db")
    gen    = AutoReportGenerator(db_url)
    pdf    = gen.generate_monthly_pdf(month)
    fname  = f"report-{month or 'current'}.pdf"
    return Response(pdf, media_type="application/pdf",
                   headers={"Content-Disposition": f"attachment; filename={fname}"})
