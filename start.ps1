# Smart City Waste Collection System - Startup Script

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "Smart City Waste Collection System" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Get project root
$projectRoot = Split-Path -Parent -Path $MyInvocation.MyCommand.Definition
Set-Location $projectRoot

Write-Host "📍 Project directory: $projectRoot" -ForegroundColor Yellow

# Check if venv exists
if (!(Test-Path ".\venv")) {
    Write-Host "❌ Virtual environment not found. Creating..." -ForegroundColor Red
    python -m venv venv
}

Write-Host "✅ Activating virtual environment..." -ForegroundColor Green
.\venv\Scripts\Activate.ps1

Write-Host "✅ Checking dependencies..." -ForegroundColor Green
pip install --upgrade pip -q
pip install -r requirements.txt -q

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "🌍 Starting Flask Application" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "📍 Open your browser: http://localhost:5000" -ForegroundColor Yellow
Write-Host "🛑 Press CTRL+C to stop the server" -ForegroundColor Yellow
Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""

# Run application
python run.py