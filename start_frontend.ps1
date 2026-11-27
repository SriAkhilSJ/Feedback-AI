# AI Feedback Intelligence System - Frontend Launcher (PowerShell)
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  AI Feedback Intelligence System" -ForegroundColor Cyan
Write-Host "  Starting Vite React Frontend..." -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

$frontendDir = "$PSScriptRoot\frontend"

if (-not (Test-Path "$frontendDir\node_modules")) {
    Write-Host "ERROR: node_modules not found. Installing packages..." -ForegroundColor Yellow
    Set-Location $frontendDir
    npm install
}

Write-Host "Frontend URL: http://localhost:5173" -ForegroundColor Green
Write-Host ""

Set-Location $frontendDir
npm run dev
