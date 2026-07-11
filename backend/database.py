# ================================================================
#  database.py — اتصال به دیتابیس و تعریف جداول
# ================================================================

from sqlalchemy import (
    create_engine, Column, Integer, String, Boolean,
    DateTime, ForeignKey, Text, JSON, func
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, relationship
from dotenv import load_dotenv
import os

load_dotenv()

DB_URL = os.getenv("DB_URL", "sqlite:///./ai_chat.db")

# برای SQLite باید check_same_thread=False باشد
connect_args = {"check_same_thread": False} if "sqlite" in DB_URL else {}
engine = create_engine(DB_URL, connect_args=connect_args, echo=False)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()


# ─────────────────────────────────────────
#  جدول کاربران
# ─────────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True, index=True)
    name          = Column(String(100), nullable=False)
    username      = Column(String(50), unique=True, nullable=False, index=True)
    hashed_password = Column(String(200), nullable=False)
    avatar        = Column(String(10), default="👤")
    department    = Column(String(100))
    title         = Column(String(100))
    is_active     = Column(Boolean, default=True)
    is_admin      = Column(Boolean, default=False)
    created_at    = Column(DateTime, server_default=func.now())
    last_login    = Column(DateTime, nullable=True)

    # رابطه با دسترسی‌ها
    permissions   = relationship("Permission", back_populates="user",
                                  cascade="all, delete-orphan")
    logs          = relationship("ActivityLog", back_populates="user")


# ─────────────────────────────────────────
#  جدول دسترسی‌ها
#  هر ردیف = یک کاربر + یک ماژول + یک دپارتمان + عملیات مجاز
# ─────────────────────────────────────────
class Permission(Base):
    __tablename__ = "permissions"

    id            = Column(Integer, primary_key=True, index=True)
    user_id       = Column(Integer, ForeignKey("users.id"), nullable=False)
    module_id     = Column(String(50), nullable=False)   # workorder, warehouse, ...
    department_id = Column(String(50), nullable=False)   # mechanical, main_store, ...
                                                         # "*" = همه دپارتمان‌ها
    # عملیات‌های مجاز به صورت JSON آرایه
    # مثال: ["view", "report", "chart", "export", "analysis"]
    operations    = Column(JSON, default=list)
    created_at    = Column(DateTime, server_default=func.now())
    updated_at    = Column(DateTime, onupdate=func.now())

    user          = relationship("User", back_populates="permissions")


# ─────────────────────────────────────────
#  جدول تعریف ماژول‌ها (قابل ویرایش از Admin)
# ─────────────────────────────────────────
class Module(Base):
    __tablename__ = "modules"

    id            = Column(String(50), primary_key=True)  # workorder
    label         = Column(String(100), nullable=False)   # دستور کار
    icon          = Column(String(10), default="📁")
    is_active     = Column(Boolean, default=True)
    sort_order    = Column(Integer, default=0)

    departments   = relationship("Department", back_populates="module",
                                  cascade="all, delete-orphan")


# ─────────────────────────────────────────
#  جدول دپارتمان‌ها
# ─────────────────────────────────────────
class Department(Base):
    __tablename__ = "departments"

    id            = Column(String(50), primary_key=True)  # mechanical
    module_id     = Column(String(50), ForeignKey("modules.id"), nullable=False)
    label         = Column(String(100), nullable=False)   # مکانیک
    icon          = Column(String(10), default="🏢")
    is_active     = Column(Boolean, default=True)
    sort_order    = Column(Integer, default=0)

    module        = relationship("Module", back_populates="departments")


# ─────────────────────────────────────────
#  جدول لاگ فعالیت‌ها
# ─────────────────────────────────────────
class ActivityLog(Base):
    __tablename__ = "activity_logs"

    id            = Column(Integer, primary_key=True, index=True)
    user_id       = Column(Integer, ForeignKey("users.id"))
    action        = Column(Text, nullable=False)
    module_id     = Column(String(50), nullable=True)
    department_id = Column(String(50), nullable=True)
    ip_address    = Column(String(50), nullable=True)
    created_at    = Column(DateTime, server_default=func.now())

    user          = relationship("User", back_populates="logs")


# ─────────────────────────────────────────
#  Dependency برای FastAPI
# ─────────────────────────────────────────
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    Base.metadata.create_all(bind=engine)
