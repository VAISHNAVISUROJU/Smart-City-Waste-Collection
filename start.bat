@echo off
cls

echo ======================================================================
echo.
echo    Smart City Waste Collection System - Starting
echo.
echo ======================================================================
echo.

REM Navigate to project directory
cd /d "%~dp0"

REM Check if venv exists
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
    echo.
)

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat

REM Install/Update dependencies
echo.
echo Installing dependencies...
pip install --upgrade pip > nul 2>&1
pip install -r requirements.txt > nul 2>&1

REM Start Flask app
echo.
echo ======================================================================
echo.
echo    Flask Application Starting...
echo.
echo    Open browser: http://localhost:5000
echo    Press CTRL+C to stop the server
echo.
echo ======================================================================
echo.

python run.py

pause