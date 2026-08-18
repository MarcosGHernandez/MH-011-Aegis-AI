# ==============================================================================
# MH-011 Aegis AI - Automated Production Deployment Script (Windows PowerShell)
# ==============================================================================

Write-Host "==================================================================" -ForegroundColor Green
Write-Host "         STARTING MH-011 AEGIS AI PRODUCTION DEPLOYMENT           " -ForegroundColor Green
Write-Host "==================================================================" -ForegroundColor Green

$BASE_DIR = Get-Location

# 1. Verify Virtual Environment
If (!(Test-Path "$BASE_DIR\.venv")) {
    Write-Host "[!] Virtual environment (.venv) not found. Creating..." -ForegroundColor Yellow
    python -m venv .venv
}

Write-Host "[+] Activating Python virtual environment..." -ForegroundColor Cyan
$env:PYTHONPATH = "."

# 2. Build React Production Bundle
Write-Host "[+] Building React C4 Frontend bundle..." -ForegroundColor Cyan
Set-Location "$BASE_DIR\frontend_react"
npm run build
Set-Location $BASE_DIR

# 3. Initialize Database & Fast Bcrypt Credentials
Write-Host "[+] Initializing SQLite database and admin credentials..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe scripts/init_db.py

# 4. Run Automated PyTest Suite
Write-Host "[+] Running automated test suite..." -ForegroundColor Cyan
.\.venv\Scripts\python.exe -m pytest tests/ -v
if ($LASTEXITCODE -ne 0) {
    Write-Host "[!] Unit tests failed! Aborting deployment." -ForegroundColor Red
    Exit 1
}

# 5. Launch Backend Server
Write-Host "==================================================================" -ForegroundColor Green
Write-Host "   MH-011 AEGIS AI IS ONLINE AND READY FOR OPERATION              " -ForegroundColor Green
Write-Host "   Consola C4 URL: http://127.0.0.1:8000/                         " -ForegroundColor Green
Write-Host "   Operator ID: admin  |  Key: admin123                          " -ForegroundColor Green
Write-Host "==================================================================" -ForegroundColor Green

.\.venv\Scripts\python.exe -m uvicorn backend.main:app --host 0.0.0.0 --port 8000
