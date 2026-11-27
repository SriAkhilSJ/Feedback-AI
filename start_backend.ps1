# AI Feedback Intelligence System - Backend Launcher (PowerShell)
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  AI Feedback Intelligence System" -ForegroundColor Cyan
Write-Host "  Starting FastAPI Backend..." -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$backendDir = "$PSScriptRoot\backend"
$venvPython = "$backendDir\venv\Scripts\python.exe"

if (-not (Test-Path $venvPython)) {
    Write-Host "ERROR: Virtual environment not found at $venvPython" -ForegroundColor Red
    Write-Host "Please run: cd backend && python -m venv venv && .\venv\Scripts\pip install -r requirements.txt" -ForegroundColor Yellow
    pause
    exit 1
}

Write-Host "Using Python: $venvPython" -ForegroundColor Green
Write-Host "Backend URL:  http://localhost:8000" -ForegroundColor Green
Write-Host "API Docs:     http://localhost:8000/docs" -ForegroundColor Green
Write-Host ""

Set-Location $backendDir
& $venvPython -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
