@echo off
echo Starting FastAPI Backend...
start "Backend" cmd /c "cd backend && uvicorn main:app --reload --port 8000"

echo Starting React Frontend...
start "Frontend" cmd /c "cd frontend && npm run dev"

echo Both services started!
