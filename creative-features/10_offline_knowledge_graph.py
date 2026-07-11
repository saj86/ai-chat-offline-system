# ================================================================
#  ۱۰. گراف دانش روابط تجهیزات (Equipment Relationship Graph)
#
#  ایده: تجهیزات با هم رابطه دارند — اگر پمپ A خراب شود
#  روی موتور B و خط تولید C هم اثر می‌گذارد.
#  این ماژول این روابط را یاد می‌گیرد و در تحلیل‌ها لحاظ می‌کند
#  ("اثر دومینو" - ویژگی که در اکثر سیستم‌های مشابه نیست)
# ================================================================

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import List, Optional
import json, os
from sqlalchemy import Column, Integer, String, Float, create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from 03_rag_engine import get_llm, KnowledgeBase
from 04_smart_query import SmartQueryEngine, get_db_url_for_module
from database import get_db, User
from main import get_current_user

router = APIRouter(prefix="/api/graph", tags=["Equipment Graph"])

Base = declarative_base()

class EquipmentRelation(Base):
    """جدول روابط بین تجهیزات"""
    __tablename__ = "equipment_relations"
    id = Column(Integer, primary_key=True)
    source_equipment = Column(String(100))   # پمپ P-003
    target_equipment = Column(String(100))   # موتور M-001
    relation_type     = Column(String(50))    # upstream/downstream/parallel/shared_power
    impact_weight     = Column(Float, default=0.5)  # 0 تا 1 — شدت اثر

graph_engine = create_engine(os.getenv("DB_URL", "sqlite:///./ai_chat.db"))
Base.metadata.create_all(graph_engine)
GraphSession = sessionmaker(bind=graph_engine)


class RelationIn(BaseModel):
    source: str
    target: str
    relation_type: str = "downstream"
    impact_weight: float = 0.5

class ImpactAnalysisRequest(BaseModel):
    equipment_name: str
    depth: int = 2  # چند سطح روابط را بررسی کند


@router.post("/relation")
async def add_relation(rel: RelationIn, user: User = Depends(get_current_user)):
    """تعریف رابطه بین دو تجهیز (یکبار توسط ادمین یا مهندس فرآیند)"""
    db = GraphSession()
    db.add(EquipmentRelation(
        source_equipment=rel.source,
        target_equipment=rel.target,
        relation_type=rel.relation_type,
        impact_weight=rel.impact_weight
    ))
    db.commit()
    db.close()
    return {"message": "رابطه ثبت شد"}


@router.get("/impact/{equipment_name}")
async def analyze_cascade_impact(
    equipment_name: str,
    depth: int = 2,
    user: User = Depends(get_current_user)
):
    """
    تحلیل اثر دومینو — اگر این تجهیز خراب شود چه چیزهایی دیگر تحت تأثیر قرار می‌گیرند
    """
    db = GraphSession()

    def get_downstream(equip: str, current_depth: int, visited: set) -> list:
        if current_depth > depth or equip in visited:
            return []
        visited.add(equip)
        relations = db.query(EquipmentRelation).filter_by(source_equipment=equip).all()
        result = []
        for r in relations:
            result.append({
                "equipment": r.target_equipment,
                "relation": r.relation_type,
                "impact": r.impact_weight,
                "depth": current_depth
            })
            result.extend(get_downstream(r.target_equipment, current_depth + 1, visited))
        return result

    affected = get_downstream(equipment_name, 1, set())
    db.close()

    if not affected:
        return {
            "equipment": equipment_name,
            "affected_count": 0,
            "message": "رابطه‌ای ثبت نشده — یا تجهیز مستقل است یا روابط آن تعریف نشده"
        }

    # تحلیل AI از اثر دومینو
    llm = get_llm()
    kb = KnowledgeBase()
    docs = kb.search(f"اثر خرابی {equipment_name} روی تجهیزات دیگر", k=4)
    context = "\n".join([d.page_content for d in docs])

    analysis = llm.invoke(f"""تو متخصص تحلیل ریسک صنعتی هستی. به فارسی پاسخ بده.

تجهیز اصلی: {equipment_name}
تجهیزات تحت تأثیر (اثر دومینو):
{json.dumps(affected, ensure_ascii=False, indent=2)}

دانش فنی:
{context or "ندارد"}

لطفاً:
۱. شدت کلی ریسک این خرابی را ارزیابی کن (کم/متوسط/بحرانی)
۲. مهم‌ترین تجهیز تحت تأثیر کدام است و چرا؟
۳. اولویت اقدام پیشگیرانه چیست؟
""")

    return {
        "equipment": equipment_name,
        "affected_count": len(affected),
        "affected_equipment": affected,
        "cascade_analysis": analysis
    }


@router.post("/auto-discover")
async def auto_discover_relations(module_id: str = "workorder",
                                   user: User = Depends(get_current_user)):
    """
    کشف خودکار روابط احتمالی بر اساس همبستگی زمانی خرابی‌ها
    (اگر همیشه با هم خراب می‌شوند احتمالاً رابطه دارند)
    """
    qe = SmartQueryEngine(get_db_url_for_module(module_id), KnowledgeBase())

    sql = """
        SELECT a.equipment_name as eq1, b.equipment_name as eq2, COUNT(*) as co_occurrence
        FROM work_orders a
        JOIN work_orders b ON ABS(DATEDIFF(a.created_date, b.created_date)) <= 1
                           AND a.equipment_name != b.equipment_name
        WHERE a.created_date >= DATE_SUB(NOW(), INTERVAL 180 DAY)
        GROUP BY a.equipment_name, b.equipment_name
        HAVING co_occurrence >= 3
        ORDER BY co_occurrence DESC
        LIMIT 20
    """
    df, _ = qe.execute_query(sql)
    suggestions = df.to_dict(orient="records") if not df.empty else []

    return {
        "discovered_relations": suggestions,
        "message": f"{len(suggestions)} رابطه احتمالی کشف شد — لطفاً تأیید کنید تا ثبت شود"
    }
