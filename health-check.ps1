# Health check script - Kiểm tra sức khỏe hệ thống

Write-Host "╔════════════════════════════════════════════════════╗" -ForegroundColor Cyan
Write-Host "║  🏥 Golden Lotus - System Health Check            ║" -ForegroundColor Cyan
Write-Host "╚════════════════════════════════════════════════════╝" -ForegroundColor Cyan
Write-Host ""

$checks = @()
$errors = @()

# 1. Check Python
Write-Host "Checking Python..." -NoNewline
$pythonCheck = python --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host " ✅" -ForegroundColor Green
    $checks += @{name = "Python"; status = "OK"; version = $pythonCheck }
} else {
    Write-Host " ❌" -ForegroundColor Red
    $errors += "Python not installed"
}

# 2. Check pip
Write-Host "Checking pip..." -NoNewline
$pipCheck = pip --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host " ✅" -ForegroundColor Green
    $checks += @{name = "pip"; status = "OK"; version = $pipCheck }
} else {
    Write-Host " ❌" -ForegroundColor Red
    $errors += "pip not found"
}

# 3. Check Docker (optional)
Write-Host "Checking Docker..." -NoNewline
$dockerCheck = docker --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host " ✅" -ForegroundColor Green
    $checks += @{name = "Docker"; status = "OK"; version = $dockerCheck }
} else {
    Write-Host " ⚠️" -ForegroundColor Yellow
}

# 4. Check .env file
Write-Host "Checking .env file..." -NoNewline
if (Test-Path ".env") {
    Write-Host " ✅" -ForegroundColor Green
    $checks += @{name = ".env file"; status = "Found" }
} else {
    Write-Host " ⚠️" -ForegroundColor Yellow
    Write-Host "         (Creating from template)" -ForegroundColor Yellow
    if (Test-Path ".env.example") {
        Copy-Item ".env.example" ".env"
        Write-Host "         Created .env from .env.example" -ForegroundColor Green
    }
}

# 5. Check ports
Write-Host "Checking ports..." -NoNewline
$port8000 = (Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue | Measure-Object).Count -eq 0
$port8080 = (Get-NetTCPConnection -LocalPort 8080 -ErrorAction SilentlyContinue | Measure-Object).Count -eq 0

if ($port8000 -and $port8080) {
    Write-Host " ✅" -ForegroundColor Green
    $checks += @{name = "Ports 8000, 8080"; status = "Available" }
} elseif ($port8000) {
    Write-Host " ⚠️" -ForegroundColor Yellow
    $errors += "Port 8080 already in use"
} elseif ($port8080) {
    Write-Host " ⚠️" -ForegroundColor Yellow
    $errors += "Port 8000 already in use"
} else {
    Write-Host " ❌" -ForegroundColor Red
    $errors += "Ports 8000 and 8080 are already in use"
}

# 6. Check requirements.txt
Write-Host "Checking requirements.txt..." -NoNewline
if (Test-Path "backend\requirements.txt") {
    Write-Host " ✅" -ForegroundColor Green
    $checks += @{name = "requirements.txt"; status = "Found" }
} else {
    Write-Host " ❌" -ForegroundColor Red
    $errors += "backend/requirements.txt not found"
}

# 7. Check frontend files
Write-Host "Checking frontend files..." -NoNewline
if ((Test-Path "frontend\index.html") -and (Test-Path "frontend\admin\login.html")) {
    Write-Host " ✅" -ForegroundColor Green
    $checks += @{name = "Frontend files"; status = "Found" }
} else {
    Write-Host " ❌" -ForegroundColor Red
    $errors += "Frontend files missing"
}

# Summary
Write-Host ""
Write-Host "────────────────────────────────────────────────────" -ForegroundColor Cyan
Write-Host "📊 Health Check Summary" -ForegroundColor Cyan
Write-Host "────────────────────────────────────────────────────" -ForegroundColor Cyan
Write-Host ""

foreach ($check in $checks) {
    Write-Host ("  ✅ {0,-25} : {1}" -f $check.name, $check.status) -ForegroundColor Green
}

if ($errors.Count -gt 0) {
    Write-Host ""
    Write-Host "⚠️  Issues Found:" -ForegroundColor Yellow
    foreach ($error in $errors) {
        Write-Host "  ❌ $error" -ForegroundColor Red
    }
    Write-Host ""
    Write-Host "Please fix these issues before starting the application." -ForegroundColor Yellow
} else {
    Write-Host ""
    Write-Host "✅ All checks passed! System is ready to start." -ForegroundColor Green
    Write-Host ""
    Write-Host "Run this to start:" -ForegroundColor Cyan
    Write-Host "  .\start-all.ps1" -ForegroundColor Yellow
}

Write-Host ""
Read-Host "Press Enter to exit"
