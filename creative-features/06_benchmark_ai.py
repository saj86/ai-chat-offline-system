# ================================================================
#  ۶. مقایسه با استاندارد صنعت (Benchmark AI)
#
#  KPI های شما را با استانداردهای جهانی مقایسه می‌کند
#  می‌گوید کجا از رقبا عقب‌اید و راه بهبود چیست
# ================================================================

from fastapi import APIRouter, Depends
from database import get_db, User
from main import get_current_user
from 03_rag_engine import KnowledgeBase, get_llm
from 04_smart_query import SmartQueryEngine, get_db_url_for_module
import os

router = APIRouter(prefix="/api/benchmark", tags=["Benchmark"])

# ── استانداردهای صنعتی (در واقعیت از دیتابیس یا API خارجی) ──
INDUSTRY_STANDARDS = {
    "maintenance": {
        "oee":              {"world_class": 85, "good": 75, "average": 65,  "unit": "%"},
        "mtbf_pump":        {"world_class": 8760, "good": 5000, "average": 2000, "unit": "ساعت"},
        "mttr":             {"world_class": 2, "good": 4, "average": 8,    "unit": "ساعت"},
        "planned_pm_ratio": {"world_class": 80, "good": 65, "average": 50, "unit": "%"},
        "maintenance_cost": {"world_class": 2, "good": 3, "average": 5,    "unit": "% RAV"},
    },
    "production": {
        "rejection_rate":   {"world_class": 0.5, "good": 2, "average": 5,  "unit": "%"},
        "changeover_time":  {"world_class": 10,  "good": 30, "average": 60, "unit": "دقیقه"},
        "on_time_delivery": {"world_class": 98,  "good": 95, "average": 90, "unit": "%"},
    },
    "warehouse": {
        "inventory_turns":  {"world_class": 12, "good": 8, "average": 4,   "unit": "دور/سال"},
        "stockout_rate":    {"world_class": 1,  "good": 3, "average": 7,   "unit": "%"},
        "fill_rate":        {"world_class": 98, "good": 95, "average": 90, "unit": "%"},
    }
}


class BenchmarkAnalyzer:
    def __init__(self, db_url: str):
        self.qe  = SmartQueryEngine(db_url, KnowledgeBase())
        self.llm = get_llm()

    def get_your_kpis(self) -> dict:
        """خواندن KPI های واقعی از دیتابیس"""
        kpis = {}
        queries = {
            "oee": """
                SELECT AVG(oee_value) as val FROM oee_log
                WHERE log_date >= DATE_SUB(NOW(), INTERVAL 30 DAY)""",
            "rejection_rate": """
                SELECT ROUND(SUM(rejected_qty)/SUM(produced_qty)*100, 2) as val
                FROM production_log
                WHERE production_date >= DATE_SUB(NOW(), INTERVAL 30 DAY)""",
            "on_time_delivery": """
                SELECT ROUND(SUM(CASE WHEN actual_delivery <= planned_delivery THEN 1 ELSE 0 END)
                             /COUNT(*)*100, 1) as val
                FROM orders WHERE status='delivered'
                  AND created_date >= DATE_SUB(NOW(), INTERVAL 30 DAY)""",
            "planned_pm_ratio": """
                SELECT ROUND(SUM(CASE WHEN work_type='PM' THEN 1 ELSE 0 END)
                             /COUNT(*)*100, 1) as val
                FROM work_orders
                WHERE created_date >= DATE_SUB(NOW(), INTERVAL 90 DAY)"""
        }
        for kpi, sql in queries.items():
            try:
                df, _ = self.qe.execute_query(sql)
                kpis[kpi] = float(df.iloc[0,0]) if not df.empty else None
            except:
                kpis[kpi] = None
        return kpis

    def compare(self, module: str = "maintenance") -> dict:
        """مقایسه با استاندارد صنعت"""
        standards = INDUSTRY_STANDARDS.get(module, {})
        your_kpis = self.get_your_kpis()
        results   = []

        for kpi, std in standards.items():
            your_val = your_kpis.get(kpi)
            if your_val is None:
                continue

            # تعیین جایگاه
            if kpi in ["rejection_rate","mttr","changeover_time","maintenance_cost","stockout_rate"]:
                # کمتر = بهتر
                if your_val <= std["world_class"]:   level = "world_class"
                elif your_val <= std["good"]:         level = "good"
                elif your_val <= std["average"]:      level = "average"
                else:                                  level = "below_average"
            else:
                # بیشتر = بهتر
                if your_val >= std["world_class"]:   level = "world_class"
                elif your_val >= std["good"]:         level = "good"
                elif your_val >= std["average"]:      level = "average"
                else:                                  level = "below_average"

            gap_to_good = std["good"] - your_val
            results.append({
                "kpi":            kpi,
                "your_value":     your_val,
                "unit":           std["unit"],
                "world_class":    std["world_class"],
                "good":           std["good"],
                "average":        std["average"],
                "level":          level,
                "gap_to_good":    abs(gap_to_good),
                "need_improve":   level in ["average","below_average"]
            })

        # تحلیل AI
        weak_points = [r for r in results if r["need_improve"]]
        strong_points = [r for r in results if not r["need_improve"]]

        ai_analysis = self._ai_benchmark_advice(weak_points, strong_points, module)

        return {
            "module": module,
            "results": results,
            "weak_count": len(weak_points),
            "strong_count": len(strong_points),
            "analysis": ai_analysis,
            "priority_actions": [r["kpi"] for r in sorted(weak_points,
                                  key=lambda x: x["gap_to_good"], reverse=True)[:3]]
        }

    def _ai_benchmark_advice(self, weak: list, strong: list, module: str) -> str:
        kb   = KnowledgeBase()
        docs = kb.search(f"بهبود {module} استاندارد جهانی best practice", k=4)
        ctx  = "\n".join([d.page_content for d in docs])

        return self.llm.invoke(f"""تو مشاور بهبود عملکرد صنعتی هستی. به فارسی پاسخ بده.

نقاط ضعف (نیاز به بهبود):
{[f"{w['kpi']}: {w['your_value']}{w['unit']} (هدف: {w['good']})" for w in weak]}

نقاط قوت (بالاتر از میانگین):
{[f"{s['kpi']}: {s['your_value']}{s['unit']}" for s in strong]}

بهترین روش‌های صنعتی:
{ctx or "اطلاعاتی موجود نیست"}

لطفاً:
۱. مهم‌ترین شکاف را نام ببر
۲. ۲-۳ اقدام عملی برای بهبود سریع پیشنهاد بده
۳. یک نقطه قوت را تبریک بگو
پاسخ کوتاه و انگیزشی به فارسی.""")


@router.get("/compare/{module}")
async def compare_with_industry(
    module: str = "maintenance",
    user: User = Depends(get_current_user)
):
    """مقایسه KPI های شما با استاندارد صنعت"""
    db_url   = get_db_url_for_module(module)
    analyzer = BenchmarkAnalyzer(db_url)
    return analyzer.compare(module)

@router.get("/standards/{module}")
async def get_standards(module: str = "maintenance"):
    """استانداردهای جهانی صنعت"""
    return INDUSTRY_STANDARDS.get(module, {})
