@echo off
echo Starting AI Feedback Intelligence System - FastAPI Backend...
cd backend
call venv\Scripts\activate.bat
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
pause
