# Startup script to start both backend and frontend

param(
    [string]$Mode = "full"
)

$ErrorActionPreference = "SilentlyContinue"

Write-Host "======================================================" -ForegroundColor Cyan
Write-Host "  Golden Lotus Restaurant Management System" -ForegroundColor Cyan
Write-Host "          Local Server Deployment" -ForegroundColor Cyan
Write-Host "======================================================" -ForegroundColor Cyan
Write-Host ""

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

if ($Mode -eq "backend" -or $Mode -eq "full") {
    Write-Host "Starting Backend..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-File", "$scriptDir\start-backend.ps1" -WindowStyle Normal
    Start-Sleep -Seconds 2
}

if ($Mode -eq "frontend" -or $Mode -eq "full") {
    Write-Host "Starting Frontend..." -ForegroundColor Yellow
    Start-Process powershell -ArgumentList "-NoExit", "-File", "$scriptDir\start-frontend.ps1" -WindowStyle Normal
    Start-Sleep -Seconds 2
}

if ($Mode -eq "full") {
    Write-Host ""
    Write-Host "Both services are starting..." -ForegroundColor Green
    Write-Host ""
    Write-Host "Frontend:  http://localhost:8080" -ForegroundColor Cyan
    Write-Host "Backend:   http://localhost:8000" -ForegroundColor Cyan
    Write-Host "API Docs:  http://localhost:8000/docs" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Press Ctrl+C in each terminal to stop services" -ForegroundColor Yellow
} elseif ($Mode -eq "backend") {
    Write-Host "Backend is starting in separate window..." -ForegroundColor Green
} elseif ($Mode -eq "frontend") {
    Write-Host "Frontend is starting in separate window..." -ForegroundColor Green
}

Write-Host ""
Read-Host "Press Enter to exit this window"
