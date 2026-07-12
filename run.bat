@echo off
REM One-command startup for Windows: runs backend + frontend together.
REM Usage: run.bat

echo Starting AI Insight backend (port 8000)...
start "AI Insight Backend" cmd /k uvicorn main:app --port 8000

timeout /t 3 /nobreak > NUL

echo Starting Streamlit dashboard (port 8501)...
streamlit run app.py
