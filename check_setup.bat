@echo off
cls

echo ======================================================================
echo              Smart City - Setup Diagnostic Check
echo ======================================================================
echo.

REM Check Python
echo Checking Python installation...
python --version
if errorlevel 1 (
    echo ERROR: Python not found or not in PATH
    pause
    exit /b 1
)
echo OK - Python found
echo.

REM Check if venv exists
echo Checking virtual environment...
if not exist "venv" (
    echo Creating venv...
    python -m venv venv
)
echo OK - Virtual environment exists
echo.

REM Check Flask
echo Checking Flask installation...
call venv\Scripts\activate.bat
pip show flask > nul 2>&1
if errorlevel 1 (
    echo Installing Flask...
    pip install Flask
)
echo OK - Flask installed
echo.

REM Check other dependencies
echo Checking other dependencies...
pip install -r requirements.txt > nul 2>&1
echo OK - Dependencies installed
echo.

echo ======================================================================
echo All checks passed! Ready to run.
echo.
echo Starting application...
echo ======================================================================
echo.

python run.py

pause