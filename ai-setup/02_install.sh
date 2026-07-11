#!/bin/bash
# ================================================================
#  اسکریپت نصب کامل — AI Chat System
#  اجرا: bash 02_install.sh
# ================================================================

set -e
echo "════════════════════════════════════════"
echo "  نصب سیستم دستیار هوشمند داده"
echo "════════════════════════════════════════"

# ── تشخیص خودکار سخت‌افزار ──
RAM_GB=$(free -g | awk '/^Mem:/{print $2}')
CPU_CORES=$(nproc)
HAS_GPU=false
GPU_VRAM=0

if command -v nvidia-smi &> /dev/null; then
  HAS_GPU=true
  GPU_VRAM=$(nvidia-smi --query-gpu=memory.total --format=csv,noheader,nounits | head -1 | awk '{print int($1/1024)}')
fi

echo "🖥  RAM: ${RAM_GB}GB | CPU: ${CPU_CORES} هسته | GPU: $([[ $HAS_GPU == true ]] && echo "${GPU_VRAM}GB VRAM" || echo "ندارد")"

# ── انتخاب خودکار مدل ──
if [[ $HAS_GPU == true ]]; then
  if   [[ $GPU_VRAM -ge 20 ]]; then LLM_MODEL="qwen2.5:32b-instruct-q4_K_M"
  elif [[ $GPU_VRAM -ge 10 ]]; then LLM_MODEL="qwen2.5:14b-instruct-q4_K_M"
  elif [[ $GPU_VRAM -ge 6  ]]; then LLM_MODEL="qwen2.5:7b-instruct-q4_K_M"
  else                               LLM_MODEL="qwen2.5:3b-instruct"
  fi
  GPU_LAYERS=999
else
  if   [[ $RAM_GB -ge 48 ]]; then LLM_MODEL="qwen2.5:14b-instruct-q4_K_M"
  elif [[ $RAM_GB -ge 24 ]]; then LLM_MODEL="qwen2.5:7b-instruct-q8_0"
  elif [[ $RAM_GB -ge 12 ]]; then LLM_MODEL="qwen2.5:7b-instruct-q4_K_M"
  else                             LLM_MODEL="qwen2.5:3b-instruct"
  fi
  GPU_LAYERS=0
fi

EMBED_MODEL="nomic-embed-text"

echo "✅ مدل انتخابی: $LLM_MODEL"
echo "✅ مدل Embedding: $EMBED_MODEL"

# ── ۱. نصب Ollama ──
echo ""
echo "[1/5] نصب Ollama..."
if ! command -v ollama &> /dev/null; then
  curl -fsSL https://ollama.com/install.sh | sh
  echo "✅ Ollama نصب شد"
else
  echo "✅ Ollama از قبل نصب است"
fi

# ── ۲. تنظیمات CPU ──
echo ""
echo "[2/5] تنظیم محیط..."
cat > /etc/systemd/system/ollama.service.d/override.conf << CONF
[Service]
Environment="OLLAMA_NUM_THREADS=${CPU_CORES}"
Environment="OLLAMA_GPU_LAYERS=${GPU_LAYERS}"
Environment="OLLAMA_NUM_CTX=4096"
Environment="OLLAMA_KEEP_ALIVE=10m"
CONF
systemctl daemon-reload
systemctl restart ollama 2>/dev/null || ollama serve &
sleep 3
echo "✅ Ollama راه‌اندازی شد"

# ── ۳. دانلود مدل‌ها ──
echo ""
echo "[3/5] دانلود مدل زبانی: $LLM_MODEL"
echo "⚠️  این ممکن است چند دقیقه طول بکشد..."
ollama pull $LLM_MODEL

echo ""
echo "[3/5] دانلود مدل Embedding: $EMBED_MODEL"
ollama pull $EMBED_MODEL

# ── ۴. نصب Python Dependencies ──
echo ""
echo "[4/5] نصب کتابخانه‌های Python..."
pip install --upgrade pip --break-system-packages 2>/dev/null || pip install --upgrade pip
pip install \
  fastapi uvicorn sqlalchemy \
  python-jose[cryptography] passlib[bcrypt] \
  python-multipart python-dotenv \
  psycopg2-binary pymysql \
  langchain langchain-community langchain-ollama \
  chromadb sentence-transformers \
  PyMuPDF python-docx openpyxl \
  pandas numpy \
  ldap3 httpx \
  --break-system-packages 2>/dev/null || \
pip install \
  fastapi uvicorn sqlalchemy \
  python-jose[cryptography] passlib[bcrypt] \
  python-multipart python-dotenv \
  psycopg2-binary pymysql \
  langchain langchain-community langchain-ollama \
  chromadb sentence-transformers \
  PyMuPDF python-docx openpyxl \
  pandas numpy ldap3 httpx

echo "✅ کتابخانه‌ها نصب شدند"

# ── ۵. ساخت فایل .env ──
echo ""
echo "[5/5] ساخت فایل تنظیمات..."

cat > .env << ENV
# ── دیتابیس ──
DB_URL=sqlite:///./ai_chat.db

# ── مدل‌ها ──
LLM_MODEL=${LLM_MODEL}
EMBED_MODEL=${EMBED_MODEL}
OLLAMA_BASE_URL=http://localhost:11434

# ── سخت‌افزار ──
CPU_ONLY=$([[ $HAS_GPU == false ]] && echo "true" || echo "false")
NUM_THREADS=${CPU_CORES}

# ── امنیت ──
SECRET_KEY=$(openssl rand -hex 32)
ACCESS_TOKEN_EXPIRE_MINUTES=60

# ── ChromaDB ──
CHROMA_PATH=./chroma_data
ENV

echo "✅ فایل .env ساخته شد"

echo ""
echo "════════════════════════════════════════"
echo "  ✅ نصب کامل شد!"
echo "  مدل: $LLM_MODEL"
echo "  اجرا: python main.py"
echo "════════════════════════════════════════"
