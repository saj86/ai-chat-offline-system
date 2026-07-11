# ================================================================
#  sso.py — پل احراز هویت چند-سیستمی
#  پشتیبانی از: JWT، Session/Cookie، LDAP، API Key
# ================================================================

from fastapi import APIRouter, Request, HTTPException, Depends
from fastapi.responses import JSONResponse, RedirectResponse
from sqlalchemy.orm import Session
from jose import jwt, JWTError
from datetime import datetime, timedelta
from typing import Optional
import httpx
import ldap3
import os
from database import get_db, User, ActivityLog
from passlib.context import CryptContext

router = APIRouter(prefix="/api/sso", tags=["SSO"])
pwd_ctx = CryptContext(schemes=["bcrypt"])

SECRET_KEY = os.getenv("SECRET_KEY", "change-me")
ALGORITHM  = "HS256"
EXPIRE_MIN = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60))

def make_token(user_id: int) -> str:
    exp = datetime.utcnow() + timedelta(minutes=EXPIRE_MIN)
    return jwt.encode({"sub": str(user_id), "exp": exp}, SECRET_KEY, ALGORITHM)

def log(db, uid, action, ip=None):
    db.add(ActivityLog(user_id=uid, action=action, ip_address=ip))
    db.commit()

def get_or_create_user(db, username, name, department="", title="", avatar="👤"):
    """کاربر را پیدا یا بساز — برای SSO خودکار"""
    user = db.query(User).filter_by(username=username).first()
    if not user:
        user = User(
            username=username, name=name,
            hashed_password=pwd_ctx.hash("sso-managed"),
            department=department, title=title,
            avatar=avatar, is_active=True
        )
        db.add(user); db.flush()
        db.commit(); db.refresh(user)
    return user


# ════════════════════════════════════════════════════════
#  روش ۱ — JWT از سیستم دیگر (Token Exchange)
#
#  سیستم اصلی توکن JWT خودش را می‌فرستد
#  ما آن را بررسی کرده و توکن چت می‌دهیم
# ════════════════════════════════════════════════════════
@router.post("/jwt-exchange")
async def jwt_exchange(request: Request, db: Session = Depends(get_db)):
    """
    سیستم اصلی JWT خودش را می‌فرستد:
    POST /api/sso/jwt-exchange
    { "external_token": "eyJ..." }
    """
    body = await request.json()
    external_token = body.get("external_token")
    if not external_token:
        raise HTTPException(400, "توکن ارسال نشده")

    # کلید عمومی سیستم اصلی از .env
    ext_secret = os.getenv("EXTERNAL_JWT_SECRET", "")
    ext_algo   = os.getenv("EXTERNAL_JWT_ALGORITHM", "HS256")
    ext_field  = os.getenv("EXTERNAL_JWT_USERNAME_FIELD", "username")  # یا "sub" یا "email"

    try:
        payload = jwt.decode(external_token, ext_secret, algorithms=[ext_algo])
    except JWTError:
        raise HTTPException(401, "توکن سیستم اصلی نامعتبر است")

    username   = payload.get(ext_field) or payload.get("sub")
    name       = payload.get("name") or payload.get("full_name") or username
    department = payload.get("department") or payload.get("dept") or ""
    title      = payload.get("title") or payload.get("role_name") or ""

    if not username:
        raise HTTPException(400, "فیلد username در توکن یافت نشد")

    user = get_or_create_user(db, username, name, department, title)
    log(db, user.id, "SSO ورود از JWT خارجی", request.client.host)
    return {"access_token": make_token(user.id), "token_type": "bearer"}


# ════════════════════════════════════════════════════════
#  روش ۲ — Session/Cookie (PHP, Django, ASP.NET)
#
#  سیستم اصلی یک endpoint دارد که اطلاعات کاربر را می‌دهد
#  ما با کوکی همان سیستم، کاربر را شناسایی می‌کنیم
# ════════════════════════════════════════════════════════
@router.post("/session")
async def session_auth(request: Request, db: Session = Depends(get_db)):
    """
    کوکی session سیستم اصلی را می‌گیریم و به API آن سیستم می‌زنیم
    POST /api/sso/session
    Cookie: PHPSESSID=xxx  (یا ASP.NET_SessionId یا sessionid)
    """
    # آدرس endpoint تأیید session در سیستم اصلی
    verify_url = os.getenv("EXTERNAL_SESSION_VERIFY_URL", "")
    if not verify_url:
        raise HTTPException(500, "EXTERNAL_SESSION_VERIFY_URL تنظیم نشده")

    # کوکی‌ها را forward می‌کنیم
    cookies = dict(request.cookies)

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(verify_url, cookies=cookies, timeout=5)
            if resp.status_code != 200:
                raise HTTPException(401, "Session نامعتبر است")
            data = resp.json()
        except httpx.RequestError:
            raise HTTPException(503, "سیستم اصلی در دسترس نیست")

    # فیلدهای پاسخ از .env قابل تنظیم است
    username   = data.get(os.getenv("SESSION_FIELD_USERNAME", "username"))
    name       = data.get(os.getenv("SESSION_FIELD_NAME", "name"), username)
    department = data.get(os.getenv("SESSION_FIELD_DEPT", "department"), "")
    title      = data.get(os.getenv("SESSION_FIELD_TITLE", "title"), "")

    if not username:
        raise HTTPException(401, "اطلاعات کاربر از سیستم اصلی دریافت نشد")

    user = get_or_create_user(db, username, name, department, title)
    log(db, user.id, "SSO ورود از Session", request.client.host)
    return {"access_token": make_token(user.id), "token_type": "bearer"}


# ════════════════════════════════════════════════════════
#  روش ۳ — LDAP / Active Directory
#
#  کاربر با یوزر و پسورد AD وارد می‌شود
# ════════════════════════════════════════════════════════
@router.post("/ldap")
async def ldap_login(request: Request, db: Session = Depends(get_db)):
    """
    POST /api/sso/ldap
    { "username": "reza", "password": "pass" }
    """
    body = await request.json()
    username = body.get("username", "").strip()
    password = body.get("password", "")

    ldap_server = os.getenv("LDAP_SERVER", "ldap://192.168.1.10")
    ldap_domain = os.getenv("LDAP_DOMAIN", "company.local")
    ldap_base   = os.getenv("LDAP_BASE_DN", "DC=company,DC=local")
    ldap_user_attr = os.getenv("LDAP_USERNAME_ATTR", "sAMAccountName")

    try:
        server = ldap3.Server(ldap_server, get_info=ldap3.ALL)
        bind_dn = f"{username}@{ldap_domain}"
        conn = ldap3.Connection(server, user=bind_dn, password=password, auto_bind=True)

        # جستجوی اطلاعات کاربر
        conn.search(
            ldap_base,
            f"({ldap_user_attr}={username})",
            attributes=["cn", "displayName", "department", "title", "mail"]
        )

        if not conn.entries:
            raise HTTPException(401, "کاربر در Active Directory یافت نشد")

        entry  = conn.entries[0]
        name   = str(entry.displayName or entry.cn or username)
        dept   = str(entry.department) if entry.department else ""
        title  = str(entry.title) if entry.title else ""
        conn.unbind()

    except ldap3.core.exceptions.LDAPBindError:
        raise HTTPException(401, "نام کاربری یا رمز عبور اشتباه است")
    except Exception as e:
        raise HTTPException(503, f"خطا در اتصال به LDAP: {str(e)}")

    user = get_or_create_user(db, username, name, dept, title)
    log(db, user.id, "SSO ورود از LDAP/AD", request.client.host)
    return {"access_token": make_token(user.id), "token_type": "bearer"}


# ════════════════════════════════════════════════════════
#  روش ۴ — API Key (برای سیستم‌های قدیمی یا موبایل)
#
#  سیستم اصلی یک API Key ثابت دارد
# ════════════════════════════════════════════════════════
@router.post("/apikey")
async def apikey_auth(request: Request, db: Session = Depends(get_db)):
    """
    POST /api/sso/apikey
    Headers: X-API-Key: xxx
    Body: { "username": "reza", "name": "رضا", "department": "برق" }
    """
    api_key = request.headers.get("X-API-Key", "")
    valid_keys = os.getenv("VALID_API_KEYS", "").split(",")

    if not api_key or api_key.strip() not in [k.strip() for k in valid_keys if k]:
        raise HTTPException(401, "API Key نامعتبر است")

    body = await request.json()
    username   = body.get("username", "").strip()
    name       = body.get("name", username)
    department = body.get("department", "")
    title      = body.get("title", "")

    if not username:
        raise HTTPException(400, "username الزامی است")

    user = get_or_create_user(db, username, name, department, title)
    log(db, user.id, "SSO ورود از API Key", request.client.host)
    return {"access_token": make_token(user.id), "token_type": "bearer"}


# ════════════════════════════════════════════════════════
#  روش ۵ — Auto-detect (گجت چت)
#
#  گجت همه روش‌ها را امتحان می‌کند
# ════════════════════════════════════════════════════════
@router.post("/auto")
async def auto_detect(request: Request, db: Session = Depends(get_db)):
    """
    گجت چت این endpoint را صدا می‌کند
    خودش تشخیص می‌دهد چه روشی استفاده کند
    """
    body = {}
    try:
        body = await request.json()
    except:
        pass

    # ۱. بررسی JWT خارجی
    ext_token = (
        body.get("token") or
        request.headers.get("X-External-Token") or
        request.headers.get("Authorization", "").replace("Bearer ", "")
    )
    if ext_token and os.getenv("EXTERNAL_JWT_SECRET"):
        try:
            return await jwt_exchange(
                _make_req({"external_token": ext_token}), db
            )
        except:
            pass

    # ۲. بررسی Session/Cookie
    if request.cookies and os.getenv("EXTERNAL_SESSION_VERIFY_URL"):
        try:
            return await session_auth(request, db)
        except:
            pass

    # ۳. بررسی API Key
    if request.headers.get("X-API-Key"):
        try:
            return await apikey_auth(request, db)
        except:
            pass

    # ۴. هیچ‌کدام — نیاز به لاگین دستی
    raise HTTPException(401, "احراز هویت خودکار ممکن نیست — لطفاً وارد شوید")
