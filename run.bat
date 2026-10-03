@echo off
chcp 65001 > nul
title 공공 웹사이트 불법광고 탐지 시스템 (Illegal Ad Radar)

echo ================================================================
echo    공공 웹사이트 불법광고 탐지 도구 (Illegal Ad Radar)
echo    Windows 11 자동 구동기
echo ================================================================
echo.

if not exist ".venv" (
    echo [안내] 가상환경(.venv)이 존재하지 않습니다. 생성을 진행합니다...
    python -m venv .venv
    call .venv\Scripts\activate.bat
    echo [안내] 필수 패키지를 설치합니다...
    pip install -r requirements.txt
    playwright install chromium
) else (
    call .venv\Scripts\activate.bat
)

if "%1"=="" (
    echo [모드] URL 인자가 없으므로 웹 UI 대시보드를 실행합니다.
    echo 브라우저가 열리지 않으면 브라우저 주소창에 http://127.0.0.1:8000 을 입력하세요.
    python main.py --ui
) else (
    echo [모드] CLI 단독 탐지 모드로 실행합니다. 대상 URL: %1
    python main.py %1
)

pause
