@echo off
setlocal EnableExtensions

cd /d "%~dp0.."

echo ========================================================================
echo   Building GitCommitAnalyzer.exe (PyInstaller Standalone x64)
echo ========================================================================

set PYTHON_EXE=python
if exist ".venv\Scripts\python.exe" set PYTHON_EXE=.venv\Scripts\python.exe

echo [1/3] Running automated pytest verification suite...
"%PYTHON_EXE%" -m pytest
if errorlevel 1 (
    echo [ERROR] Unit tests failed. Aborting build.
    exit /b 1
)

if not exist "assets\app_icon.ico" (
    echo [2/3] Generating assets\app_icon.ico...
    "%PYTHON_EXE%" scripts\generate_icon.py
) else (
    echo [2/3] Verified assets\app_icon.ico exists.
)

echo [3/3] Compiling standalone Windows executable...
"%PYTHON_EXE%" -m PyInstaller --clean --noconfirm build_windows.spec
if errorlevel 1 (
    echo [ERROR] PyInstaller build failed.
    exit /b 1
)

echo.
echo [SUCCESS] Standalone executable created: dist\GitCommitAnalyzer.exe
endlocal & exit /b 0
