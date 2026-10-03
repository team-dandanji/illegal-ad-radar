@echo off
setlocal
cd /d "%~dp0"

echo ================================================================
echo    Illegal Ad Radar - Windows 11 Launcher
echo ================================================================
echo.

set "VENV_DIR=%~dp0.venv"
set "PYTHON_EXE=%VENV_DIR%\Scripts\python.exe"

if exist "%PYTHON_EXE%" goto :run_app

echo [*] Virtual environment not found. Creating .venv...
python -m venv "%VENV_DIR%"
if errorlevel 1 (
    echo [ERROR] Failed to create virtual environment. Please ensure Python is installed.
    pause
    exit /b 1
)

echo [*] Installing required packages...
"%PYTHON_EXE%" -m pip install --upgrade pip
"%PYTHON_EXE%" -m pip install -r requirements.txt
"%VENV_DIR%\Scripts\playwright.exe" install chromium

:run_app
if "%~1"=="" goto :start_ui

echo [*] Running CLI Scan for: %~1
"%PYTHON_EXE%" main.py "%~1"
goto :end

:start_ui
echo [*] Launching Web UI Dashboard...
echo [*] Opening browser at http://127.0.0.1:8000
"%PYTHON_EXE%" main.py --ui

:end
echo.
pause
