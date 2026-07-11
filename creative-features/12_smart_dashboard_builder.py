# ================================================================
#  ۱۲. ساخت‌دهنده داشبورد هوشمند (Smart Dashboard Builder)
#
#  ایده منحصربه‌فرد: مدیر می‌گوید "یه داشبورد برام بساز که
#  OEE و خرابی‌ها و موجودی رو نشون بده"
#  AI خودکار SQL می‌نویسد، نمودار انتخاب می‌کند، چیدمان می‌سازد
#  و داشبورد شخصی‌سازی‌شده ذخیره می‌کند — بدون کدنویسی
# ================================================================

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime
from pydantic import BaseModel
from typing import List, Optional
from database import get_db, Base, User
from main import get_current_user
from 03_rag_engine import get_llm
from 04_smart_query import SmartQueryEngine, get_db_url_for_module
from datetime import datetime
import json

router = APIRouter(prefix="/api/dashboard-builder", tags=["Dashboard Builder"])

class DashboardConfig(Base):
    __tablename__ = "saved_dashboards"
    id         = Column(Integer, primary_key=True)
    user_id    = Column(Integer)
    name       = Column(String(200))
    description= Column(Text)
    config     = Column(Text)   # JSON
    is_public  = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class BuildRequest(BaseModel):
    description: str   # "داشبورد OEE و خرابی و موجودی بحرانی"
    module_ids: List[str] = ["workorder"]
    save_name: Optional[str] = None

@router.post("/build")
async def build_dashboard(
    req: BuildRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    توضیح فارسی → داشبورد کامل با ویجت‌های مناسب
    """
    llm = get_llm()
    widgets = []

    # از AI می‌خواهیم ویجت‌های مناسب را انتخاب کند
    widget_prompt = f"""کاربر این داشبورد را می‌خواهد: "{req.description}"

لیست ویجت‌های موجود:
- kpi_card: کارت عدد بزرگ (مثلاً OEE امروز)
- bar_chart: نمودار ستونی (مقایسه)
- line_chart: نمودار خطی (روند)
- pie_chart: نمودار دایره‌ای (سهم)
- data_table: جدول داده (لیست)
- alert_list: لیست هشدارها
- gauge: گیج دایره‌ای (درصد)

فقط یک JSON معتبر برگردان. مثال:
{{
  "widgets": [
    {{"type":"kpi_card","title":"OEE","sql":"SELECT AVG(oee) FROM oee_log WHERE DATE(log_date)=CURDATE()","icon":"📊","color":"#1a6b5c"}},
    {{"type":"bar_chart","title":"خرابی هفتگی","sql":"SELECT equipment_name,COUNT(*) as cnt FROM work_orders WHERE created_date >= DATE_SUB(NOW(),INTERVAL 7 DAY) GROUP BY equipment_name ORDER BY cnt DESC LIMIT 8","x":"equipment_name","y":"cnt"}}
  ]
}}

برای: {req.description}
JSON:"""

    raw = llm.invoke(widget_prompt)
    try:
        # پاکسازی و parse
        import re
        json_match = re.search(r'\{.*\}', raw, re.DOTALL)
        config = json.loads(json_match.group()) if json_match else {"widgets": []}
    except:
        config = {"widgets": []}

    # اجرای SQL هر ویجت و گرفتن داده واقعی
    for mod in req.module_ids:
        qe = SmartQueryEngine(get_db_url_for_module(mod), None)
        for w in config.get("widgets", []):
            if w.get("sql"):
                try:
                    df, _ = qe.execute_query(w["sql"])
                    w["data"] = df.to_dict(orient="records")[:50]
                    w["has_data"] = not df.empty
                except Exception as e:
                    w["data"] = []
                    w["error"] = str(e)

    # ذخیره داشبورد
    if req.save_name:
        saved = DashboardConfig(
            user_id=user.id,
            name=req.save_name,
            description=req.description,
            config=json.dumps(config, ensure_ascii=False)
        )
        db.add(saved); db.commit(); db.refresh(saved)
        config["saved_id"] = saved.id

    return {"config": config, "widget_count": len(config.get("widgets", []))}

@router.get("/saved")
async def list_saved_dashboards(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    dashboards = db.query(DashboardConfig).filter(
        (DashboardConfig.user_id == user.id) | (DashboardConfig.is_public == True)
    ).order_by(DashboardConfig.created_at.desc()).all()
    return [{"id": d.id, "name": d.name, "description": d.description,
             "is_public": d.is_public, "created_at": str(d.created_at)} for d in dashboards]
