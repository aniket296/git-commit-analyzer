@echo off
setlocal EnableExtensions

cd /d "%~dp0.."

echo ========================================================================
echo   Building Windows Installer (PyInstaller + Inno Setup)
echo ========================================================================

call scripts\build_exe.bat
if errorlevel 1 (
    echo [ERROR] Executable build failed. Cannot create installer.
    exit /b 1
)

set ISCC_PATH=
where ISCC.exe >nul 2>&1
if not errorlevel 1 (
    for /f "delims=" %%I in ('where ISCC.exe') do set ISCC_PATH=%%I
)

if "%ISCC_PATH%"=="" if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe" (
    set ISCC_PATH=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe
)
if "%ISCC_PATH%"=="" if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe" (
    set ISCC_PATH=%ProgramFiles%\Inno Setup 6\ISCC.exe
)

if "%ISCC_PATH%"=="" (
    echo.
    echo [WARN] Inno Setup Compiler (ISCC.exe) was not found on this machine.
    echo [INFO] Graceful fallback: standalone executable is ready at:
    echo        dist\GitCommitAnalyzer.exe
    echo [INFO] To build the Windows Setup installer, install Inno Setup 6 from:
    echo        https://jrsoftware.org/isinfo.php
    endlocal & exit /b 0
)

echo [*] Compiling Inno Setup installer using "%ISCC_PATH%"...
"%ISCC_PATH%" installer\setup.iss
if errorlevel 1 (
    echo [ERROR] Inno Setup compilation failed.
    exit /b 1
)

echo.
echo [SUCCESS] Windows Installer created in installer\output\
endlocal & exit /b 0
