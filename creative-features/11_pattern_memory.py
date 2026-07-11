# ================================================================
#  ۱۱. حافظه الگو — سیستم یادگیری از رفتار کاربران (Pattern Memory)
#
#  ایده منحصربه‌فرد: سیستم رفتار کاربران را ثبت می‌کند
#  و متوجه می‌شود که هر کاربر معمولاً چه سوالاتی می‌پرسد
#  سپس پیش از پرسیدن، پیشنهاد می‌دهد — مثل Google Autocomplete
#  اما برای داده صنعتی شما
# ================================================================

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import Column, Integer, String, DateTime, Text, func
from database import get_db, Base, User
from main import get_current_user
import json
from datetime import datetime

router = APIRouter(prefix="/api/memory", tags=["Pattern Memory"])

class QueryPattern(Base):
    __tablename__ = "query_patterns"
    id         = Column(Integer, primary_key=True)
    user_id    = Column(Integer)
    module_id  = Column(String(50))
    question   = Column(Text)
    intent     = Column(String(50))  # report/diagnose/predict
    count      = Column(Integer, default=1)
    last_used  = Column(DateTime, default=datetime.utcnow)
    was_useful = Column(Integer, default=1)  # کاربر like زد؟

@router.get("/suggestions")
async def get_smart_suggestions(
    module_id: str = None,
    partial: str = "",   # متن جزئی که کاربر تایپ کرده
    limit: int = 5,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    پیشنهاد هوشمند سوال بر اساس:
    ۱. تاریخچه این کاربر (شخصی‌سازی‌شده)
    ۲. پرتکرارترین سوالات همه کاربران همین ماژول
    ۳. ارتباط با متن جزئی که دارد تایپ می‌کند
    """
    from 03_rag_engine import KnowledgeBase
    kb = KnowledgeBase()

    # ۱. تاریخچه شخصی کاربر
    personal = db.query(QueryPattern).filter(
        QueryPattern.user_id == user.id,
        QueryPattern.was_useful == 1
    )
    if module_id:
        personal = personal.filter(QueryPattern.module_id == module_id)
    if partial:
        personal = personal.filter(QueryPattern.question.contains(partial))
    personal = personal.order_by(
        QueryPattern.count.desc(), QueryPattern.last_used.desc()
    ).limit(3).all()

    # ۲. ترند کلی همه کاربران
    trending = db.query(
        QueryPattern.question,
        func.sum(QueryPattern.count).label("total")
    ).filter(QueryPattern.was_useful == 1)
    if module_id:
        trending = trending.filter(QueryPattern.module_id == module_id)
    trending = trending.group_by(QueryPattern.question)\
                       .order_by(func.sum(QueryPattern.count).desc())\
                       .limit(3).all()

    # ترکیب و حذف تکراری
    suggestions = []
    seen = set()
    for p in personal:
        if p.question not in seen:
            suggestions.append({"text": p.question, "type": "personal", "count": p.count})
            seen.add(p.question)
    for t in trending:
        if t.question not in seen:
            suggestions.append({"text": t.question, "type": "trending", "count": int(t.total)})
            seen.add(t.question)

    # ۳. جستجوی معنایی در نالج اگر partial داده شده
    if partial and len(partial) > 3:
        semantic = kb.search(partial, k=2)
        for doc in semantic:
            src = doc.metadata.get("filename", "")
            suggestions.append({"text": f"اطلاعات {src} درباره: {partial}", "type": "knowledge"})

    return {"suggestions": suggestions[:limit]}

@router.post("/record")
async def record_query(
    question: str,
    module_id: str,
    intent: str = "report",
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """ثبت سوال در حافظه الگو"""
    existing = db.query(QueryPattern).filter_by(
        user_id=user.id, module_id=module_id, question=question
    ).first()
    if existing:
        existing.count += 1
        existing.last_used = datetime.utcnow()
    else:
        db.add(QueryPattern(
            user_id=user.id, module_id=module_id,
            question=question, intent=intent
        ))
    db.commit()
    return {"recorded": True}

@router.post("/feedback/{pattern_id}")
async def mark_useful(pattern_id: int, useful: bool,
                      user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """کاربر می‌گوید پاسخ مفید بود یا نه"""
    p = db.query(QueryPattern).filter_by(id=pattern_id, user_id=user.id).first()
    if p:
        p.was_useful = 1 if useful else 0
        db.commit()
    return {"updated": True}
