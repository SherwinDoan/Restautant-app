# Startup script for backend on Windows

Write-Host "=== Golden Lotus Restaurant - Backend Startup ===" -ForegroundColor Cyan
Write-Host ""

# Check Python
$pythonCheck = python --version 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Python not found! Please install Python 3.8+" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Python version: $pythonCheck" -ForegroundColor Green

# Navigate to backend directory
Set-Location backend

# Create virtual environment if it doesn't exist
if (!(Test-Path "venv")) {
    Write-Host "`n📦 Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

# Activate virtual environment
Write-Host "✓ Activating virtual environment..." -ForegroundColor Green
& .\venv\Scripts\Activate.ps1

# Install requirements
Write-Host "`n📥 Installing dependencies..." -ForegroundColor Yellow
pip install -q -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    Write-Host "❌ Failed to install dependencies" -ForegroundColor Red
    exit 1
}
Write-Host "✓ Dependencies installed" -ForegroundColor Green

# Check .env file
if (!(Test-Path ".env")) {
    Write-Host "`n⚠️  .env file not found. Creating from example..." -ForegroundColor Yellow
    Copy-Item "..\\.env.example" ".env" -Force
    Write-Host "✓ .env created. Please update with your configuration." -ForegroundColor Green
}

# Start backend
Write-Host "`n🚀 Starting FastAPI server..." -ForegroundColor Green
Write-Host "📍 API available at: http://localhost:8000" -ForegroundColor Cyan
Write-Host "📚 Docs available at: http://localhost:8000/docs" -ForegroundColor Cyan
Write-Host ""

uvicorn main:app --reload --host 0.0.0.0 --port 8000
