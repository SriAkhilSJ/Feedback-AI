# AI Feedback Intelligence System - Start All (PowerShell)
# Launches backend and frontend in separate windows

$root = $PSScriptRoot

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  AI Feedback Intelligence System" -ForegroundColor Cyan
Write-Host "  Launching all services..." -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Start backend in a new PowerShell window
Start-Process powershell -ArgumentList "-NoExit", "-File", "$root\start_backend.ps1" -WindowStyle Normal

Start-Sleep -Seconds 2

# Start frontend in a new PowerShell window  
Start-Process powershell -ArgumentList "-NoExit", "-File", "$root\start_frontend.ps1" -WindowStyle Normal

Write-Host ""
Write-Host "Services are starting in separate windows." -ForegroundColor Green
Write-Host ""
Write-Host "  Backend:  http://localhost:8000" -ForegroundColor Yellow
Write-Host "  API Docs: http://localhost:8000/docs" -ForegroundColor Yellow
Write-Host "  Frontend: http://localhost:5173" -ForegroundColor Yellow
Write-Host ""
Write-Host "Open http://localhost:5173 in your browser once both windows are ready." -ForegroundColor Cyan
