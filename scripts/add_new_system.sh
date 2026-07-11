#!/bin/bash
# ================================================================
#  add_new_system.sh — اضافه کردن دیتابیس و نالج جدید
#  اجرا: bash add_new_system.sh
# ================================================================

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

APP_DIR="$(cd "$(dirname "$0")" && pwd)"
API="http://localhost:8000"

echo ""
echo "════════════════════════════════════════"
echo "  ➕ اضافه کردن سیستم جدید"
echo "════════════════════════════════════════"
echo ""

# ── دریافت اطلاعات ──
read -p "نام ماژول (انگلیسی بدون فاصله، مثل: crm): " MOD_ID
read -p "نام نمایشی فارسی (مثل: مدیریت مشتریان): " MOD_LABEL
read -p "ایموجی ماژول (مثل: 👥): " MOD_ICON
echo ""
echo "نوع دیتابیس:"
echo "  1) SQL Server   2) PostgreSQL   3) Oracle"
echo "  4) MySQL        5) MongoDB      6) SQLite"
read -p "انتخاب (1-6): " DB_CHOICE

case $DB_CHOICE in
  1) DB_DRIVER="mssql+pyodbc"; DEFAULT_PORT=1433 ;;
  2) DB_DRIVER="postgresql"; DEFAULT_PORT=5432 ;;
  3) DB_DRIVER="oracle+cx_oracle"; DEFAULT_PORT=1521 ;;
  4) DB_DRIVER="mysql+pymysql"; DEFAULT_PORT=3306 ;;
  5) DB_DRIVER="mongodb"; DEFAULT_PORT=27017 ;;
  6) DB_DRIVER="sqlite"; DEFAULT_PORT=0 ;;
  *) echo "انتخاب نامعتبر"; exit 1 ;;
esac

if [ "$DB_DRIVER" != "sqlite" ]; then
  read -p "آدرس سرور دیتابیس: " DB_HOST
  read -p "پورت [$DEFAULT_PORT]: " DB_PORT
  DB_PORT="${DB_PORT:-$DEFAULT_PORT}"
  read -p "نام دیتابیس: " DB_NAME
  read -p "نام کاربری: " DB_USER
  read -s -p "رمز عبور: " DB_PASS; echo ""
  if [ "$DB_CHOICE" = "1" ]; then
    DB_CONN="${DB_DRIVER}://${DB_USER}:${DB_PASS}@${DB_HOST}:${DB_PORT}/${DB_NAME}?driver=ODBC+Driver+17+for+SQL+Server"
  elif [ "$DB_CHOICE" = "3" ]; then
    DB_CONN="${DB_DRIVER}://${DB_USER}:${DB_PASS}@${DB_HOST}:${DB_PORT}/${DB_NAME}"
  else
    DB_CONN="${DB_DRIVER}://${DB_USER}:${DB_PASS}@${DB_HOST}:${DB_PORT}/${DB_NAME}"
  fi
else
  read -p "مسیر فایل SQLite (مثل: ./crm.db): " SQLITE_PATH
  DB_CONN="sqlite:///${SQLITE_PATH}"
fi

read -p "مسیر PDF/Word آموزشی (یا Enter برای بعداً): " PDF_PATH
echo ""

# ── گرفتن توکن ادمین ──
echo -e "${BLUE}🔐 ورود با حساب ادمین...${NC}"
read -p "نام کاربری ادمین: " ADMIN_USER
read -s -p "رمز ادمین: " ADMIN_PASS; echo ""

TOKEN=$(curl -s -X POST "$API/api/auth/login" \
  -d "username=$ADMIN_USER&password=$ADMIN_PASS" \
  | python3 -c "import sys,json;d=json.load(sys.stdin);print(d.get('access_token',''))" 2>/dev/null)

if [ -z "$TOKEN" ]; then
  echo -e "\033[0;31m❌ ورود ناموفق — سرور در دسترس است؟\033[0m"
  exit 1
fi
echo -e "${GREEN}✅ ورود موفق${NC}"
echo ""

# ── ۱. اضافه رشته اتصال به .env ──
echo -e "${BLUE}[1/4] اضافه کردن رشته اتصال...${NC}"
ENV_KEY="DB_$(echo $MOD_ID | tr '[:lower:]' '[:upper:]')"
echo "" >> "$APP_DIR/.env"
echo "# ماژول $MOD_LABEL" >> "$APP_DIR/.env"
echo "$ENV_KEY=$DB_CONN" >> "$APP_DIR/.env"
echo -e "${GREEN}✅ $ENV_KEY اضافه شد${NC}"

# ── ۲. ساخت ماژول از طریق API ──
echo -e "${BLUE}[2/4] ساخت ماژول در سیستم...${NC}"
RESULT=$(curl -s -X POST "$API/api/admin/modules" \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"id\":\"$MOD_ID\",\"label\":\"$MOD_LABEL\",\"icon\":\"$MOD_ICON\",\"is_active\":true,\"sort_order\":99}")
echo -e "${GREEN}✅ ماژول $MOD_LABEL ساخته شد${NC}"

# ── ۳. آموزش نالج ──
if [ ! -z "$PDF_PATH" ] && [ -d "$PDF_PATH" ]; then
  echo -e "${BLUE}[3/4] آموزش نالج از $PDF_PATH...${NC}"
  DEST="$APP_DIR/knowledge/$MOD_ID"
  mkdir -p "$DEST"
  cp -r "$PDF_PATH/"* "$DEST/" 2>/dev/null || true
  python3 -c "
from rag_engine import KnowledgeBase
kb = KnowledgeBase()
kb.add_folder('knowledge/$MOD_ID', tag='$MOD_ID')
print(f'✅ نالج اضافه شد — مجموع: {kb.count()} تکه')
" 2>/dev/null || echo -e "${YELLOW}⚠️ آموزش نالج بعداً انجام دهید${NC}"
else
  echo -e "${YELLOW}[3/4] نالج بعداً اضافه می‌شود${NC}"
fi

# ── ۴. تست اتصال ──
echo -e "${BLUE}[4/4] تست اتصال دیتابیس...${NC}"
python3 -c "
import sqlalchemy as sa
try:
    e = sa.create_engine('$DB_CONN')
    with e.connect() as c: c.execute(sa.text('SELECT 1'))
    print('✅ اتصال موفق')
except Exception as ex:
    print(f'⚠️ تست ناموفق: {ex}')
" 2>/dev/null

echo ""
echo "════════════════════════════════════════"
echo -e "${GREEN}  ✅ سیستم $MOD_LABEL اضافه شد!${NC}"
echo ""
echo "  مراحل بعدی:"
echo "  1. از پنل ادمین، دسترسی کاربران را تنظیم کنید"
if [ -z "$PDF_PATH" ]; then
echo "  2. نالج اضافه کنید:"
echo "     cp *.pdf knowledge/$MOD_ID/"
echo "     python -c \"from rag_engine import KnowledgeBase; kb=KnowledgeBase(); kb.add_folder('knowledge/$MOD_ID')\""
fi
echo "  3. سرور را restart کنید:"
echo "     systemctl restart ai-chat"
echo "════════════════════════════════════════"
