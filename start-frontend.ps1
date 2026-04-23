# Startup script for frontend on Windows

Write-Host "=== Golden Lotus Restaurant - Frontend Startup ===" -ForegroundColor Cyan
Write-Host ""

# Check if frontend directory exists
if (!(Test-Path "frontend")) {
    Write-Host "❌ Frontend directory not found!" -ForegroundColor Red
    exit 1
}

# Start a simple HTTP server
Write-Host "🚀 Starting local HTTP server for frontend..." -ForegroundColor Green
Write-Host "📍 Frontend available at: http://localhost:8080" -ForegroundColor Cyan
Write-Host ""

cd frontend

# Try Python built-in server
$pythonCheck = python --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host "Using Python HTTP server..." -ForegroundColor Green
    python -m http.server 8080
} else {
    Write-Host "Python not found. Please install Python 3.8+" -ForegroundColor Red
    exit 1
}
