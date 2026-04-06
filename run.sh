#!/bin/bash
# Script para iniciar Systematic Search com FastAPI + Streamlit

set -e

echo "🚀 Starting Systematic Search..."

# Check if requirements are installed
if ! python -c "import fastapi; import streamlit" 2>/dev/null; then
    echo "📦 Installing dependencies..."
    pip install -r requirements.txt
fi

# Create directories
mkdir -p exports
mkdir -p logs

# Initialize database
echo "💾 Initializing database..."
python -c "from backend.database.database import init_db; init_db()"

# Start FastAPI in background
echo "🔧 Starting FastAPI server..."
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload > logs/api.log 2>&1 &
API_PID=$!

# Wait for API to start
echo "⏳ Waiting for API to be ready..."
for i in {1..30}; do
    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        echo "✅ API is ready!"
        break
    fi
    echo "  Attempt $i/30..."
    sleep 1
done

if ! curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo "❌ API failed to start"
    kill $API_PID 2>/dev/null || true
    exit 1
fi

# Start Streamlit
echo "🎨 Starting Streamlit frontend..."
streamlit run app.py --server.port 8501 --logger.level=info

# Cleanup on exit
trap "kill $API_PID" EXIT
