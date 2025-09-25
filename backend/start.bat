@echo off
REM 업비트 자동거래 봇 Windows 실행 스크립트

echo ========================================
echo 업비트 자동거래 봇 시작
echo ========================================

REM Python 버전 확인
python --version
if errorlevel 1 (
    echo Python이 설치되어 있지 않습니다.
    echo Python 3.11 이상을 설치하세요.
    pause
    exit /b 1
)

REM 가상환경 활성화 (존재하는 경우)
if exist "venv\Scripts\activate.bat" (
    echo 가상환경 활성화...
    call venv\Scripts\activate.bat
)

REM 환경 설정 파일 확인
if not exist ".env" (
    echo .env 파일이 없습니다.
    echo .env.example을 복사하여 .env 파일을 생성하고 API 키를 설정하세요.
    pause
    exit /b 1
)

REM 로그 디렉토리 생성
if not exist "logs" mkdir logs

REM 의존성 설치 (필요한 경우)
echo 의존성 확인 중...
pip install -r requirements.txt --quiet

REM 애플리케이션 실행
echo 서버 시작 중...
echo 서버가 시작되면 http://localhost:8000 에서 확인할 수 있습니다.
echo 종료하려면 Ctrl+C를 누르세요.
echo ========================================

python run.py

pause