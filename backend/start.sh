#!/bin/bash

# 업비트 자동거래 봇 Linux/macOS 실행 스크립트

echo "========================================"
echo "업비트 자동거래 봇 시작"
echo "========================================"

# Python 버전 확인
if ! command -v python3 &> /dev/null; then
    echo "Python3이 설치되어 있지 않습니다."
    echo "Python 3.11 이상을 설치하세요."
    exit 1
fi

echo "Python 버전: $(python3 --version)"

# 가상환경 활성화 (존재하는 경우)
if [ -f "venv/bin/activate" ]; then
    echo "가상환경 활성화..."
    source venv/bin/activate
fi

# 환경 설정 파일 확인
if [ ! -f ".env" ]; then
    echo ".env 파일이 없습니다."
    echo ".env.example을 복사하여 .env 파일을 생성하고 API 키를 설정하세요."
    echo "cp .env.example .env"
    exit 1
fi

# 로그 디렉토리 생성
mkdir -p logs

# 의존성 설치 (필요한 경우)
echo "의존성 확인 중..."
pip3 install -r requirements.txt --quiet

# TA-Lib 설치 확인 (Linux/macOS)
if ! python3 -c "import talib" 2>/dev/null; then
    echo "TA-Lib 라이브러리가 설치되어 있지 않습니다."
    echo "다음 명령어로 설치하세요:"
    echo "Ubuntu/Debian: sudo apt-get install libta-lib-dev"
    echo "macOS: brew install ta-lib"
    echo "그 후 pip3 install TA-Lib"
    read -p "계속하시겠습니까? (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

# 애플리케이션 실행
echo "서버 시작 중..."
echo "서버가 시작되면 http://localhost:8000 에서 확인할 수 있습니다."
echo "종료하려면 Ctrl+C를 누르세요."
echo "========================================"

python3 run.py