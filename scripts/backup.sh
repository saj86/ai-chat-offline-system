#!/bin/bash
# ================================================================
#  backup.sh — بکاپ کامل سیستم دستیار هوشمند داده
#  اجرا: bash backup.sh
#  زمان‌بندی خودکار: 0 2 * * * /app/backup.sh
# ================================================================

set -e
APP_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKUP_ROOT="${BACKUP_ROOT:-/backup}"
DATE_TAG=$(date +%Y%m%d_%H%M)
BACKUP_DIR="$BACKUP_ROOT/ai-chat-$DATE_TAG"

GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

log_ok()   { echo -e "${GREEN}  ✅ $1${NC}"; }
log_warn() { echo -e "${YELLOW}  ⚠️  $1${NC}"; }
log_err()  { echo -e "${RED}  ❌ $1${NC}"; }
log_info() { echo -e "  🔄 $1"; }

echo ""
echo "════════════════════════════════════════"
echo "  💾 بکاپ دستیار هوشمند داده"
echo "  تاریخ: $(date '+%Y-%m-%d %H:%M')"
echo "════════════════════════════════════════"

mkdir -p "$BACKUP_DIR"

# ── ۱. ChromaDB ──
log_info "بکاپ ChromaDB..."
if [ -d "$APP_DIR/chroma_data" ]; then
    cp -r "$APP_DIR/chroma_data" "$BACKUP_DIR/"
    log_ok "chroma_data ($(du -sh $APP_DIR/chroma_data 2>/dev/null | cut -f1))"
else
    log_warn "chroma_data یافت نشد"
fi

# ── ۲. فایل‌های نالج ──
log_info "بکاپ فایل‌های نالج..."
if [ -d "$APP_DIR/knowledge" ]; then
    cp -r "$APP_DIR/knowledge" "$BACKUP_DIR/"
    COUNT=$(find "$APP_DIR/knowledge" -type f 2>/dev/null | wc -l)
    log_ok "knowledge ($COUNT فایل)"
fi

# ── ۳. دیتابیس SQLite ──
log_info "بکاپ دیتابیس..."
if [ -f "$APP_DIR/ai_chat.db" ]; then
    if command -v sqlite3 &>/dev/null; then
        sqlite3 "$APP_DIR/ai_chat.db" ".backup '$BACKUP_DIR/ai_chat.db'"
    else
        cp "$APP_DIR/ai_chat.db" "$BACKUP_DIR/"
    fi
    log_ok "ai_chat.db"
fi

# ── ۴. PostgreSQL (اگه داری) ──
if [ ! -z "$POSTGRES_DB" ] && command -v pg_dump &>/dev/null; then
    log_info "بکاپ PostgreSQL..."
    PGPASSWORD="$POSTGRES_PASSWORD" pg_dump \
        -U "${POSTGRES_USER:-postgres}" \
        -h "${POSTGRES_HOST:-localhost}" \
        "$POSTGRES_DB" > "$BACKUP_DIR/postgres_backup.sql" 2>/dev/null
    log_ok "PostgreSQL dump"
fi

# ── ۵. تنظیمات ──
log_info "بکاپ تنظیمات..."
[ -f "$APP_DIR/.env" ] && cp "$APP_DIR/.env" "$BACKUP_DIR/.env.backup"
[ -f "$APP_DIR/permissions.config.js" ] && cp "$APP_DIR/permissions.config.js" "$BACKUP_DIR/"
log_ok "فایل‌های تنظیمات"

# ── ۶. لیست مدل‌های Ollama ──
mkdir -p "$BACKUP_DIR/ollama_info"
ollama list > "$BACKUP_DIR/ollama_info/models_list.txt" 2>/dev/null || true
log_ok "لیست مدل‌های Ollama ذخیره شد"

# ── ۷. فشرده‌سازی ──
log_info "فشرده‌سازی..."
mkdir -p "$BACKUP_ROOT"
cd "$(dirname $BACKUP_DIR)"
ARCHIVE="$BACKUP_ROOT/ai-chat-backup-$DATE_TAG.tar.gz"
tar -czf "$ARCHIVE" "$(basename $BACKUP_DIR)/"
rm -rf "$BACKUP_DIR"
SIZE=$(du -sh "$ARCHIVE" | cut -f1)
log_ok "آرشیو ساخته شد: $SIZE"

# ── ۸. نگه داشتن فقط ۷ بکاپ اخیر ──
log_info "پاک کردن بکاپ‌های قدیمی..."
cd "$BACKUP_ROOT"
ls -t ai-chat-backup-*.tar.gz 2>/dev/null | tail -n +8 | xargs rm -f 2>/dev/null || true
REMAINING=$(ls ai-chat-backup-*.tar.gz 2>/dev/null | wc -l)
log_ok "$REMAINING بکاپ نگه داشته شد"

# ── ۹. ارسال به سرور (اختیاری) ──
if [ ! -z "$SYNC_SERVER" ]; then
    log_info "ارسال به سرور $SYNC_SERVER..."
    rsync -az --progress "$ARCHIVE" "$SYNC_SERVER:${SYNC_PATH:-/backup/}" 2>/dev/null
    if [ $? -eq 0 ]; then
        log_ok "انتقال به سرور موفق"
    else
        log_warn "انتقال به سرور ناموفق — محلی ذخیره شد"
    fi
fi

echo ""
echo "════════════════════════════════════════"
echo -e "${GREEN}  ✅ بکاپ کامل شد!${NC}"
echo "  فایل: $ARCHIVE"
echo "  حجم:  $SIZE"
echo "════════════════════════════════════════"
echo ""

# لاگ در فایل
LOG_FILE="$APP_DIR/backup.log"
echo "[$(date '+%Y-%m-%d %H:%M')] SUCCESS - $ARCHIVE - $SIZE" >> "$LOG_FILE"
