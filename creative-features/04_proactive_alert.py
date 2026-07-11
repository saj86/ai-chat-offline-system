# ================================================================
#  ۴. هشدار پیشگیرانه هوشمند
#
#  هر شب AI دیتابیس را اسکن می‌کند
#  الگوهای خطرناک را پیدا می‌کند
#  قبل از وقوع مشکل پیام می‌فرستد
# ================================================================

from fastapi import APIRouter, BackgroundTasks, Depends
from sqlalchemy.orm import Session
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import smtplib, json, os
from email.mime.text import MIMEText
from database import get_db, User
from 03_rag_engine import KnowledgeBase, get_llm
from 04_smart_query import SmartQueryEngine, get_db_url_for_module

router = APIRouter(prefix="/api/alerts", tags=["Proactive Alerts"])

# ── قوانین هشدار (از دیتابیس یا config) ──
ALERT_RULES = [
    {
        "id": "high_failure_rate",
        "name": "نرخ خرابی بالا",
        "severity": "critical",
        "sql": """
            SELECT equipment_name, COUNT(*) as failures
            FROM work_orders
            WHERE created_date >= DATE_SUB(NOW(), INTERVAL 7 DAY)
              AND status IN ('open','in_progress')
            GROUP BY equipment_name
            HAVING failures >= 3
            ORDER BY failures DESC
        """,
        "message_template": "تجهیز {equipment_name} در ۷ روز گذشته {failures} بار خراب شده"
    },
    {
        "id": "critical_stock",
        "name": "کمبود قطعه بحرانی",
        "severity": "high",
        "sql": """
            SELECT part_name, current_stock, reorder_point,
                   (reorder_point - current_stock) as shortage
            FROM spare_parts
            WHERE current_stock < reorder_point
              AND is_critical = 1
            ORDER BY shortage DESC
        """,
        "message_template": "قطعه {part_name} موجودی {current_stock} دارد (نیاز: {reorder_point})"
    },
    {
        "id": "overdue_pm",
        "name": "PM معوق",
        "severity": "medium",
        "sql": """
            SELECT equipment_name, last_pm_date,
                   DATEDIFF(NOW(), last_pm_date) as days_overdue,
                   pm_interval_days
            FROM equipment_pm_schedule
            WHERE DATEDIFF(NOW(), last_pm_date) > pm_interval_days
              AND is_active = 1
            ORDER BY days_overdue DESC
        """,
        "message_template": "{equipment_name}: PM از {days_overdue} روز پیش معوق است"
    },
    {
        "id": "production_drop",
        "name": "افت ناگهانی تولید",
        "severity": "high",
        "sql": """
            SELECT
              AVG(CASE WHEN production_date >= DATE_SUB(NOW(), INTERVAL 3 DAY)
                       THEN produced_qty END) as recent_avg,
              AVG(CASE WHEN production_date BETWEEN DATE_SUB(NOW(), INTERVAL 14 DAY)
                                                AND DATE_SUB(NOW(), INTERVAL 4 DAY)
                       THEN produced_qty END) as baseline_avg
            FROM production_log
        """,
        "message_template": "تولید ۳ روز اخیر ({recent_avg:.0f}) نسبت به میانگین ({baseline_avg:.0f}) افت کرده"
    }
]


class SmartAlertEngine:
    def __init__(self):
        self.llm = get_llm()
        self.kb  = KnowledgeBase()

    async def scan_all(self, db_url: str) -> list[dict]:
        """اسکن همه قوانین هشدار"""
        qe = SmartQueryEngine(db_url, self.kb)
        triggered = []

        for rule in ALERT_RULES:
            try:
                df, _ = qe.execute_query(rule["sql"])
                if df.empty:
                    continue

                # تولید پیام برای هر ردیف
                for _, row in df.iterrows():
                    try:
                        msg = rule["message_template"].format(**row.to_dict())
                    except:
                        msg = str(row.to_dict())

                    # تحلیل AI
                    ai_advice = self._get_advice(rule["name"], row.to_dict())

                    triggered.append({
                        "rule_id":  rule["id"],
                        "name":     rule["name"],
                        "severity": rule["severity"],
                        "message":  msg,
                        "data":     row.to_dict(),
                        "advice":   ai_advice
                    })
            except Exception as e:
                print(f"خطا در قانون {rule['id']}: {e}")

        return triggered

    def _get_advice(self, rule_name: str, data: dict) -> str:
        """توصیه کوتاه AI"""
        docs = self.kb.search(f"{rule_name} راه‌حل اقدام", k=3)
        context = "\n".join([d.page_content for d in docs])
        return self.llm.invoke(
            f"""یک توصیه کوتاه (۲ جمله) برای این هشدار بده:
{rule_name}: {json.dumps(data, ensure_ascii=False)}
دانش فنی: {context}
توصیه فارسی:"""
        )

    def send_email(self, alerts: list[dict], recipients: list[str]):
        """ارسال ایمیل هشدار"""
        if not alerts:
            return
        smtp_host = os.getenv("SMTP_HOST", "localhost")
        smtp_port = int(os.getenv("SMTP_PORT", "25"))
        sender    = os.getenv("ALERT_FROM", "alert@company.local")

        critical = [a for a in alerts if a["severity"] == "critical"]
        high     = [a for a in alerts if a["severity"] == "high"]
        medium   = [a for a in alerts if a["severity"] == "medium"]

        body = f"""گزارش هشدار خودکار سیستم هوشمند
        
🔴 بحرانی ({len(critical)}):
""" + "\n".join([f"  • {a['message']}\n    توصیه: {a['advice']}" for a in critical])

        body += f"\n\n🟠 مهم ({len(high)}):\n"
        body += "\n".join([f"  • {a['message']}" for a in high])
        body += f"\n\n🟡 متوسط ({len(medium)}):\n"
        body += "\n".join([f"  • {a['message']}" for a in medium])

        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = f"⚠️ {len(alerts)} هشدار جدید — سیستم هوشمند"
        msg["From"]    = sender
        msg["To"]      = ", ".join(recipients)

        with smtplib.SMTP(smtp_host, smtp_port) as smtp:
            smtp.send_message(msg)


# ── زمان‌بندی خودکار ──
engine  = SmartAlertEngine()
scheduler = AsyncIOScheduler()

@scheduler.scheduled_job("cron", hour=7, minute=0)   # هر روز ساعت ۷ صبح
async def morning_scan():
    db_url = os.getenv("DB_URL", "sqlite:///./ai_chat.db")
    alerts = await engine.scan_all(db_url)
    if alerts:
        recipients = os.getenv("ALERT_EMAILS", "").split(",")
        if recipients:
            engine.send_email(alerts, recipients)
        print(f"✅ {len(alerts)} هشدار ارسال شد")

@scheduler.scheduled_job("cron", hour="*/4")         # هر ۴ ساعت بررسی فوری
async def critical_scan():
    db_url = os.getenv("DB_URL", "sqlite:///./ai_chat.db")
    alerts = await engine.scan_all(db_url)
    critical = [a for a in alerts if a["severity"] == "critical"]
    if critical:
        recipients = os.getenv("ALERT_EMAILS", "").split(",")
        engine.send_email(critical, recipients)

scheduler.start()


# ── API ──
@router.get("/scan")
async def manual_scan():
    """اسکن دستی همه هشدارها"""
    db_url = os.getenv("DB_URL", "sqlite:///./ai_chat.db")
    alerts = await engine.scan_all(db_url)
    return {"total": len(alerts), "alerts": alerts}

@router.get("/rules")
async def list_rules():
    return [{"id": r["id"], "name": r["name"], "severity": r["severity"]}
            for r in ALERT_RULES]
