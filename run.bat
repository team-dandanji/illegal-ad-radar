@echo off
setlocal
cd /d "%~dp0"

echo ================================================================
echo    Illegal Ad Radar - launcher
echo ================================================================

set "PY=%~dp0.venv\Scripts\python.exe"

if exist "%PY%" goto :check_deps
echo [*] Creating virtual environment (.venv) ...
python -m venv "%~dp0.venv"
if errorlevel 1 goto :no_python

:check_deps
"%PY%" -c "import fastapi, uvicorn, playwright, pydantic, dotenv" 1>nul 2>nul
if not errorlevel 1 goto :check_browser
echo [*] Installing packages ...
"%PY%" -m pip install --disable-pip-version-check -r "%~dp0requirements.txt"
if errorlevel 1 goto :pip_failed

:check_browser
if exist "%~dp0.venv\.browser_ready" goto :run
echo [*] Installing Chromium for Playwright (Edge is used as fallback if this fails) ...
"%PY%" -m playwright install chromium
if not errorlevel 1 echo ok> "%~dp0.venv\.browser_ready"

:run
if "%~1"=="" goto :ui
"%PY%" "%~dp0main.py" %*
goto :end

:ui
echo [*] Starting dashboard: http://127.0.0.1:8000
"%PY%" "%~dp0main.py" --ui
goto :end

:no_python
echo [ERROR] Python 3.9+ is required. Install it from https://www.python.org and retry.
goto :end

:pip_failed
echo [ERROR] Package installation failed. Check the internet connection and retry.

:end
echo.
pause
