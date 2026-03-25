@echo off
title GestureOS Setup ^& Runner
cd /d "%~dp0"

echo ===========================================================
echo        GestureOS - AI Background Assistant Setup
echo ===========================================================
echo.
echo Checking for Python...
python --version >nul 2>&1
IF %ERRORLEVEL% NEQ 0 (
    echo [ERROR] Python is not installed or not in your system PATH!
    echo.
    echo Please install Python:
    echo 1. Open the Microsoft Store and search for "Python 3.11"
    echo 2. OR download from python.org
    echo 3. IMPORTANT: When installing, make sure to check the box:
    echo    "Add python.exe to PATH"
    echo.
    pause
    exit /b
)

echo [OK] Python is installed.
echo.
echo Installing underlying AI dependencies (this may take a minute)...
python -m pip install -r requirements.txt
echo [OK] Dependencies installed.

echo.
echo Starting GestureOS in the background...
wscript.exe run_hidden.vbs

echo.
echo ===========================================================
echo [SUCCESS] GestureOS is now active in the background!
echo ===========================================================
echo - YOUR DASHBOARD IS NOW OPENING...
echo - If it doesn't open manually visit: http://localhost:5000
echo - NOTE: To connect a Mobile Device remotely, use the Dashboard UI!
echo.
start http://localhost:5000
echo ===========================================================
echo To STOP the assistant completely, double-click "stop_assistant.bat".
echo ===========================================================
pause
