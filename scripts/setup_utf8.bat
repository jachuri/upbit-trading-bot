@echo off
chcp 65001 > nul
set PYTHONIOENCODING=utf-8
set PYTHONLEGACYWINDOWSFSENCODING=0
set PYTHONUTF8=1
set PYTHONLEGACYWINDOWSSTDIO=0

echo UTF-8 환경 설정 완료
echo.
echo 환경 변수 설정:
echo   PYTHONIOENCODING=utf-8
echo   PYTHONLEGACYWINDOWSFSENCODING=0
echo   PYTHONUTF8=1
echo   PYTHONLEGACYWINDOWSSTDIO=0
echo.
echo 코드페이지: UTF-8 (65001)
echo.

REM Python 스크립트 실행 (인자가 있는 경우)
if "%1"=="" (
    echo 사용법: setup_utf8.bat [python_script.py]
) else (
    python %*
)
