#!/bin/bash
set -e
echo "🧠 Starting AI Chat System..."

# Start Ollama
ollama serve &
sleep 8

# Wait for Ollama
MAX=60; COUNT=0
while ! curl -s http://localhost:11434/api/tags > /dev/null 2>&1; do
    sleep 2; COUNT=$((COUNT+2))
    [ $COUNT -ge $MAX ] && echo "❌ Ollama timeout" && exit 1
done
echo "✅ Ollama ready"

# Pull models if missing
LLM=${LLM_MODEL:-qwen2.5:7b-instruct-q4_K_M}
ollama list | grep -q "$(echo $LLM | cut -d: -f1)" || ollama pull $LLM
ollama list | grep -q "nomic-embed-text" || ollama pull nomic-embed-text

# Seed database
cd /app/backend
python3 seed.py 2>/dev/null || true

# Start FastAPI
export PYTHONPATH="/app/ai-setup:/app/creative-features"
echo "🚀 Server starting on port 8000..."
exec uvicorn main:app --host 0.0.0.0 --port 8000 --workers 1
