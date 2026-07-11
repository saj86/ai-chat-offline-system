# ================================================================
#  main.py — FastAPI Backend
#  اجرا: uvicorn main:app --reload --port 8000
# ================================================================

from fastapi import FastAPI, Depends, HTTPException, status, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy import func
from jose import JWTError, jwt
from passlib.context import CryptContext
from datetime import datetime, timedelta
from pydantic import BaseModel
from typing import Optional, List
from dotenv import load_dotenv
import os

from sso import router as sso_router
from database import (
    get_db, create_tables,
    User, Permission, Module, Department, ActivityLog
)

load_dotenv()

SECRET_KEY = os.getenv("SECRET_KEY", "change-me-in-production")
ALGORITHM  = "HS256"
EXPIRE_MIN = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60))
ORIGINS    = os.getenv("ALLOWED_ORIGINS", "*").split(",")

pwd_ctx   = CryptContext(schemes=["bcrypt"])
oauth2    = OAuth2PasswordBearer(tokenUrl="/api/auth/login")

app = FastAPI(title="AI Chat API", version="1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.on_event("startup")
def startup():
    create_tables()


# ─────────────────────────────────────────
#  Schemas
# ─────────────────────────────────────────
class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"

class UserOut(BaseModel):
    id: int
    name: str
    username: str
    avatar: str
    department: Optional[str]
    title: Optional[str]
    is_admin: bool

class PermissionOut(BaseModel):
    module_id: str
    department_id: str
    operations: List[str]

class ModuleOut(BaseModel):
    id: str
    label: str
    icon: str
    departments: List[dict]

class ConfigOut(BaseModel):
    user: UserOut
    modules: List[ModuleOut]
    permissions: List[PermissionOut]

class PermUpdateIn(BaseModel):
    user_id: int
    module_id: str
    department_id: str
    operations: List[str]

class UserCreateIn(BaseModel):
    name: str
    username: str
    password: str
    avatar: Optional[str] = "👤"
    department: Optional[str] = ""
    title: Optional[str] = ""
    is_admin: Optional[bool] = False

class UserUpdateIn(BaseModel):
    name: Optional[str]
    department: Optional[str]
    title: Optional[str]
    is_active: Optional[bool]
    is_admin: Optional[bool]


# ─────────────────────────────────────────
#  JWT Helpers
# ─────────────────────────────────────────
def create_token(user_id: int) -> str:
    expire = datetime.utcnow() + timedelta(minutes=EXPIRE_MIN)
    return jwt.encode({"sub": str(user_id), "exp": expire}, SECRET_KEY, ALGORITHM)

def get_current_user(token: str = Depends(oauth2), db: Session = Depends(get_db)) -> User:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        uid = int(payload["sub"])
    except (JWTError, KeyError, ValueError):
        raise HTTPException(status_code=401, detail="توکن نامعتبر است")
    user = db.query(User).filter_by(id=uid, is_active=True).first()
    if not user:
        raise HTTPException(status_code=401, detail="کاربر یافت نشد")
    return user

def require_admin(user: User = Depends(get_current_user)) -> User:
    if not user.is_admin:
        raise HTTPException(status_code=403, detail="دسترسی فقط برای مدیر سیستم")
    return user

def log_action(db, user_id, action, module_id=None, dept_id=None, ip=None):
    db.add(ActivityLog(
        user_id=user_id, action=action,
        module_id=module_id, department_id=dept_id,
        ip_address=ip
    ))
    db.commit()


# ─────────────────────────────────────────
#  AUTH
# ─────────────────────────────────────────
@app.post("/api/auth/login", response_model=TokenOut)
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db), request: Request = None):
    user = db.query(User).filter_by(username=form.username, is_active=True).first()
    if not user or not pwd_ctx.verify(form.password, user.hashed_password):
        raise HTTPException(status_code=400, detail="نام کاربری یا رمز اشتباه است")
    # آپدیت زمان آخرین ورود
    user.last_login = datetime.utcnow()
    db.commit()
    log_action(db, user.id, "ورود به سیستم", ip=request.client.host if request else None)
    return TokenOut(access_token=create_token(user.id))


@app.post("/api/auth/logout")
def logout(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    log_action(db, user.id, "خروج از سیستم")
    return {"message": "خروج موفق"}


# ─────────────────────────────────────────
#  CONFIG — همه چیز یکجا (مهم‌ترین endpoint)
# ─────────────────────────────────────────
@app.get("/api/config", response_model=ConfigOut)
def get_config(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    فرانت با یک درخواست همه چیز را می‌گیرد:
    - اطلاعات کاربر
    - لیست ماژول‌ها و دپارتمان‌ها
    - دسترسی‌های این کاربر
    """
    # ماژول‌ها و دپارتمان‌ها
    modules_db = db.query(Module).filter_by(is_active=True).order_by(Module.sort_order).all()
    modules_out = []
    for m in modules_db:
        depts = db.query(Department).filter_by(module_id=m.id, is_active=True)\
                  .order_by(Department.sort_order).all()
        modules_out.append(ModuleOut(
            id=m.id, label=m.label, icon=m.icon,
            departments=[{"id": d.id, "label": d.label, "icon": d.icon} for d in depts]
        ))

    # دسترسی‌های کاربر
    perms = db.query(Permission).filter_by(user_id=user.id).all()
    perms_out = [PermissionOut(
        module_id=p.module_id,
        department_id=p.department_id,
        operations=p.operations or []
    ) for p in perms]

    return ConfigOut(
        user=UserOut(
            id=user.id, name=user.name, username=user.username,
            avatar=user.avatar, department=user.department,
            title=user.title, is_admin=user.is_admin
        ),
        modules=modules_out,
        permissions=perms_out
    )


# ─────────────────────────────────────────
#  ADMIN — مدیریت کاربران
# ─────────────────────────────────────────
@app.get("/api/admin/users")
def list_users(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    users = db.query(User).order_by(User.id).all()
    result = []
    for u in users:
        perms = db.query(Permission).filter_by(user_id=u.id).all()
        result.append({
            "id": u.id, "name": u.name, "username": u.username,
            "avatar": u.avatar, "department": u.department,
            "title": u.title, "is_active": u.is_active,
            "is_admin": u.is_admin, "last_login": u.last_login,
            "permissions": [{"module_id": p.module_id,
                             "department_id": p.department_id,
                             "operations": p.operations} for p in perms]
        })
    return result


@app.post("/api/admin/users")
def create_user(data: UserCreateIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    if db.query(User).filter_by(username=data.username).first():
        raise HTTPException(status_code=400, detail="نام کاربری تکراری است")
    user = User(
        name=data.name, username=data.username,
        hashed_password=pwd_ctx.hash(data.password),
        avatar=data.avatar, department=data.department,
        title=data.title, is_admin=data.is_admin
    )
    db.add(user); db.commit(); db.refresh(user)
    log_action(db, admin.id, f"ایجاد کاربر: {data.username}")
    return {"id": user.id, "message": "کاربر ایجاد شد"}


@app.put("/api/admin/users/{user_id}")
def update_user(user_id: int, data: UserUpdateIn,
                admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    user = db.query(User).filter_by(id=user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="کاربر یافت نشد")
    for field, val in data.dict(exclude_none=True).items():
        setattr(user, field, val)
    db.commit()
    log_action(db, admin.id, f"ویرایش کاربر: {user.username}")
    return {"message": "کاربر بروزرسانی شد"}


@app.delete("/api/admin/users/{user_id}")
def delete_user(user_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    user = db.query(User).filter_by(id=user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="کاربر یافت نشد")
    # deactivate به جای حذف
    user.is_active = False
    db.commit()
    log_action(db, admin.id, f"غیرفعال‌سازی کاربر: {user.username}")
    return {"message": "کاربر غیرفعال شد"}


# ─────────────────────────────────────────
#  ADMIN — مدیریت دسترسی‌ها
# ─────────────────────────────────────────
@app.get("/api/admin/permissions/{user_id}")
def get_user_permissions(user_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    perms = db.query(Permission).filter_by(user_id=user_id).all()
    return [{"module_id": p.module_id, "department_id": p.department_id,
             "operations": p.operations} for p in perms]


@app.put("/api/admin/permissions")
def update_permission(data: PermUpdateIn,
                      admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """یک دسترسی را اضافه/ویرایش/حذف کن"""
    perm = db.query(Permission).filter_by(
        user_id=data.user_id,
        module_id=data.module_id,
        department_id=data.department_id
    ).first()

    if not data.operations:
        # عملیات خالی = حذف دسترسی
        if perm:
            db.delete(perm)
    elif perm:
        perm.operations = data.operations
    else:
        db.add(Permission(
            user_id=data.user_id,
            module_id=data.module_id,
            department_id=data.department_id,
            operations=data.operations
        ))

    db.commit()
    target = db.query(User).filter_by(id=data.user_id).first()
    log_action(db, admin.id,
               f"تغییر دسترسی {data.module_id}/{data.department_id} برای {target.username if target else data.user_id}")
    return {"message": "دسترسی بروزرسانی شد"}


@app.delete("/api/admin/permissions/{user_id}/{module_id}")
def remove_module_access(user_id: int, module_id: str,
                         admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """حذف کامل دسترسی یک کاربر به یک ماژول"""
    db.query(Permission).filter_by(user_id=user_id, module_id=module_id).delete()
    db.commit()
    return {"message": f"دسترسی به {module_id} حذف شد"}


# ─────────────────────────────────────────
#  ADMIN — ماژول‌ها و دپارتمان‌ها
# ─────────────────────────────────────────
@app.get("/api/admin/modules")
def list_modules(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return db.query(Module).order_by(Module.sort_order).all()

@app.post("/api/admin/modules")
def create_module(data: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    m = Module(**data)
    db.add(m); db.commit()
    return {"message": "ماژول ایجاد شد"}

@app.post("/api/admin/departments")
def create_department(data: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    d = Department(**data)
    db.add(d); db.commit()
    return {"message": "دپارتمان ایجاد شد"}


# ─────────────────────────────────────────
#  LOGS
# ─────────────────────────────────────────
@app.get("/api/admin/logs")
def get_logs(limit: int = 100, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    logs = db.query(ActivityLog).order_by(ActivityLog.created_at.desc()).limit(limit).all()
    return [{
        "id": l.id, "user": l.user.name if l.user else "?",
        "action": l.action, "module": l.module_id,
        "department": l.department_id, "ip": l.ip_address,
        "time": l.created_at.strftime("%Y/%m/%d %H:%M") if l.created_at else ""
    } for l in logs]


@app.get("/api/my/logs")
def my_logs(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    logs = db.query(ActivityLog).filter_by(user_id=user.id)\
             .order_by(ActivityLog.created_at.desc()).limit(50).all()
    return [{"action": l.action, "module": l.module_id,
             "time": l.created_at.strftime("%H:%M") if l.created_at else ""} for l in logs]


# ─────────────────────────────────────────
#  HEALTH CHECK
# ─────────────────────────────────────────
@app.get("/api/health")
def health():
    return {"status": "ok", "version": "1.0"}

app.include_router(sso_router)
