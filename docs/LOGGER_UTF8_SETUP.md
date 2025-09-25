# Windows 환경에서 Loguru UTF-8 인코딩 설정 가이드

## 📋 개요

Windows 환경에서 Loguru 라이브러리 사용 시 발생하는 UTF-8 인코딩 문제를 해결하는 종합 가이드입니다.

## 🚨 문제 상황

```
UnicodeEncodeError: 'cp949' codec can't encode character '\U0001f680' in position 105
```

- Windows의 기본 인코딩(CP949)과 유니코드 이모지 간 충돌
- 한글과 이모지가 포함된 로그 메시지 출력 실패
- Loguru colorize 옵션에서 인코딩 오류 발생

## ✅ 해결 방안

### 1. 자동 설정 스크립트 실행

```bash
# UTF-8 환경 설정 스크립트 실행
cd C:\Project\Upbit_test\scripts
python setup_utf8_windows.py
```

### 2. 배치 스크립트 사용

```cmd
# 명령 프롬프트에서
setup_utf8.bat your_python_script.py
```

### 3. PowerShell 스크립트 사용

```powershell
# PowerShell에서
.\setup_utf8.ps1 your_python_script.py
```

### 4. Python 코드에서 직접 사용

```python
from backend.utils.logger import setup_logger, log_trade_execution

# 로거 초기화
logger = setup_logger("INFO")

# 거래 로그 출력 (이모지와 한글 포함)
log_trade_execution("KRW-BTC", "buy", 0.001, 50000000)
```

## 🔧 주요 기능

### 1. UTF-8 강제 설정
- 환경 변수 자동 설정
- stdout/stderr UTF-8 재구성
- 안전한 폴백 메커니즘

### 2. Loguru 최적화
- 컬러 출력 지원 (가능한 경우)
- 안전한 메시지 인코딩
- 파일 로그 UTF-8 저장

### 3. 다양한 로그 타입 지원
- 거래 실행 로그: `💰`
- 전략 신호 로그: `📊`
- 리스크 관리 로그: `⚠️`
- 시스템 성능 로그: `⚡`
- API 호출 로그: `✅`/`❌`

## 📁 파일 구조

```
backend/
├── utils/
│   └── logger.py              # 기본 로거 (풍부한 기능)
├── src/
│   └── utils/
│       └── logger.py          # 간단한 로거 (설정 기반)
scripts/
├── setup_utf8_windows.py      # UTF-8 설정 스크립트
├── setup_utf8.bat            # Windows 배치 스크립트
└── setup_utf8.ps1            # PowerShell 스크립트
```

## 🎯 사용 예시

### 거래 로그
```python
log_trade_execution("KRW-BTC", "buy", 0.001, 50000000)
# 출력: 💰 TRADE_EXECUTION | KRW-BTC | BUY | Amount: 0.00100000 | Price: 50,000,000 | Type: MARKET | Value: 50,000원
```

### 전략 신호 로그
```python
log_strategy_signal("KRW-ETH", "BUY", "HIGH_RISK", {"RSI": 25.5, "MACD": 0.02}, 0.85)
# 출력: 📊 STRATEGY_SIGNAL | KRW-ETH | BUY | Strategy: HIGH_RISK | Confidence: 85.00% | Indicators: RSI: 25.5 | MACD: 0.02
```

### 리스크 관리 로그
```python
log_risk_management("KRW-XRP", "STOP_LOSS", 1000, 950, -5.0)
# 출력: ⚠️ RISK_MANAGEMENT | KRW-XRP | STOP_LOSS | Current: 1,000 | Trigger: 950 | PnL: -5.00%
```

### 시스템 성능 로그
```python
log_system_performance(25.3, 512.7, 45, 3)
# 출력: ⚡ SYSTEM_PERFORMANCE | CPU: 25.3% | Memory: 512.7MB | Latency: 45ms | Positions: 3
```

### API 호출 로그
```python
log_api_call("/api/v1/orders", "POST", 200, 123.4)
# 출력: ✅ API_SUCCESS | POST /api/v1/orders | Status: 200 | Time: 123ms
```

## 🛠️ 기술적 세부사항

### 환경 변수 설정
```python
PYTHONIOENCODING=utf-8
PYTHONLEGACYWINDOWSFSENCODING=0
PYTHONUTF8=1
PYTHONLEGACYWINDOWSSTDIO=0
```

### stdout 재구성
```python
# Python 3.7+
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

# 폴백 방식
sys.stdout = io.TextIOWrapper(
    sys.stdout.buffer,
    encoding='utf-8',
    errors='replace',
    line_buffering=True
)
```

### 안전한 메시지 처리
```python
def safe_log_message(message: str) -> str:
    try:
        return message.encode('utf-8', errors='replace').decode('utf-8')
    except Exception:
        return message.encode('ascii', errors='ignore').decode('ascii')
```

## 🧪 테스트 결과

```
현재 시스템 인코딩 정보:
   - stdout 인코딩: utf-8
   - stderr 인코딩: utf-8
   - 파일시스템 인코딩: utf-8
   - 로케일 인코딩: cp949
   - 플랫폼: win32

UTF-8 인코딩 테스트:
   ✅ 🎯 UTF-8 인코딩 테스트: 한글과 이모지가 정상적으로 출력됩니다!
   ✅ 🔍 디버그 메시지: 특수문자 ₩, €, ¥, £ 테스트
   ✅ ⚠️ 경고 메시지: 한글 인코딩 검증 완료
   ✅ ❌ 에러 메시지: 유니코드 문자 처리 확인
```

## 📊 로그 파일 구조

```
logs/
├── trading_bot_20250924.log      # 일반 로그 (모든 레벨)
├── trading_bot_error_20250924.log # 에러 로그 (ERROR 이상)
└── trades_20250924.log           # 거래 전용 로그
```

## ⚡ 성능 최적화

- **catch=True**: 예외 발생 시 로그 시스템 중단 방지
- **errors='replace'**: 인코딩 불가 문자 안전 처리
- **UTF-8 파일 저장**: 모든 로그 파일이 UTF-8로 저장
- **컬러 출력 폴백**: colorize 실패 시 자동으로 단순 형식 사용

## 🔍 문제 해결

### 1. Loguru 설치 확인
```bash
pip install loguru
```

### 2. 권한 문제
- 관리자 권한으로 명령 프롬프트 실행
- 또는 사용자 디렉토리에 로그 파일 저장

### 3. 인코딩 재확인
```python
import sys
print(f"stdout encoding: {sys.stdout.encoding}")
```

### 4. 환경 변수 확인
```python
import os
print(os.environ.get('PYTHONIOENCODING'))
```

## 🎉 결론

이제 Windows 환경에서도 한글과 이모지가 포함된 로그를 안전하게 사용할 수 있습니다!

- ✅ CP949 인코딩 문제 해결
- ✅ 이모지와 특수문자 정상 출력
- ✅ Loguru colorize 기능 지원
- ✅ 안전한 폴백 메커니즘 구현
- ✅ 자동화된 설정 스크립트 제공