#!/bin/bash
# One-command startup: runs backend + frontend together.
# Usage: ./run.sh

set -e

echo "Starting AI Insight backend (port 8000)..."
uvicorn main:app --port 8000 &
BACKEND_PID=$!

sleep 2

echo "Starting Streamlit dashboard (port 8501)..."
streamlit run app.py

# Cleanup backend when streamlit exits
kill $BACKEND_PID 2>/dev/null || true
