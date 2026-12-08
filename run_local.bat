@echo off
setlocal EnableExtensions

cd /d "%~dp0"

echo ========================================================================
echo   Local Git Commit Analyzer ^& Metrics Tool - Local Launcher
echo ========================================================================

if not exist ".venv\Scripts\python.exe" (
    echo [1/3] Creating local Python virtual environment (.venv)...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Python 3.11+ was not found on PATH.
        pause
        exit /b 1
    )
    echo [2/3] Installing dependencies from requirements.txt...
    ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul 2>&1
    ".venv\Scripts\pip.exe" install -r requirements.txt
    if errorlevel 1 (
        echo [ERROR] Failed to install dependencies.
        pause
        exit /b 1
    )
)

if not exist "assets\app_icon.ico" (
    echo [*] Generating application icon...
    ".venv\Scripts\python.exe" scripts\generate_icon.py
)

echo [3/3] Launching Git Commit Analyzer...
".venv\Scripts\python.exe" -m src.main %*
set EXIT_CODE=%ERRORLEVEL%

endlocal & exit /b %EXIT_CODE%
