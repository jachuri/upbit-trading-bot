# 업비트 자동투자봇 테스트 시스템

이 디렉터리는 업비트 자동투자봇의 포괄적인 테스트 시스템을 포함합니다.

## 📁 디렉터리 구조

```
tests/
├── __init__.py                    # 테스트 패키지 초기화
├── conftest.py                    # pytest 설정 및 공통 픽스처
├── pytest.ini                    # pytest 설정 파일
├── requirements.txt               # 테스트 의존성 라이브러리
├── run_tests.py                   # 테스트 실행 스크립트
├── test_scenarios.py              # 실전 시나리오 테스트
├── README.md                      # 이 파일
│
├── unit/                          # 단위 테스트
│   ├── __init__.py
│   ├── test_upbit_api.py         # API 연동 테스트
│   ├── test_technical_analysis.py # 기술적 분석 테스트
│   ├── test_capital_management.py # 자금 관리 테스트
│   └── test_websocket_client.py  # WebSocket 테스트
│
├── integration/                   # 통합 테스트
│   ├── __init__.py
│   └── test_trading_engine.py    # 거래 엔진 통합 테스트
│
├── performance/                   # 성능 테스트
│   ├── __init__.py
│   ├── test_latency.py          # 지연시간 테스트
│   └── test_load.py             # 부하 테스트
│
├── mock/                         # 모의 데이터
│   ├── __init__.py
│   └── upbit_mock_data.py       # 업비트 API 모의 데이터
│
└── fixtures/                     # 테스트 픽스처
    ├── __init__.py
    └── sample_data.py           # 샘플 데이터
```

## 🚀 빠른 시작

### 1. 의존성 설치

```bash
pip install -r tests/requirements.txt
```

### 2. 모든 테스트 실행

```bash
# Python으로 실행
python tests/run_tests.py

# 또는 pytest로 직접 실행
pytest tests/
```

### 3. 특정 테스트 실행

```bash
# 단위 테스트만
python tests/run_tests.py --type unit

# 통합 테스트만
python tests/run_tests.py --type integration

# 성능 테스트만
python tests/run_tests.py --type performance
```

## 📋 테스트 카테고리

### 🔬 단위 테스트 (Unit Tests)

개별 구성요소의 기능을 검증합니다.

- **API 연동 테스트**: 업비트 API 호출, 인증, 오류 처리
- **기술적 분석 테스트**: RSI, MACD, 볼린저 밴드 계산 정확성
- **자금 관리 테스트**: 동적 자금 배분, 리스크 관리
- **WebSocket 테스트**: 실시간 데이터 수신, 메시지 처리

```bash
# 단위 테스트 실행 (커버리지 포함)
python tests/run_tests.py --type unit --coverage

# 특정 단위 테스트 실행
python tests/run_tests.py --file tests/unit/test_upbit_api.py
```

### 🔗 통합 테스트 (Integration Tests)

여러 구성요소 간의 연동을 검증합니다.

- **거래 엔진 통합**: API + 분석 + 주문 실행 전체 파이프라인
- **실시간 데이터 처리**: WebSocket + 신호 생성 + 주문 연계
- **다중 코인 동시 처리**: 5개 코인 병렬 거래 시스템

```bash
# 통합 테스트 실행
python tests/run_tests.py --type integration

# 실전 시나리오 테스트
python tests/test_scenarios.py
```

### ⚡ 성능 테스트 (Performance Tests)

시스템의 성능과 확장성을 검증합니다.

- **지연시간 테스트**: 1초 이내 주문 실행 검증
- **부하 테스트**: 동시 처리 능력, 시스템 한계점 측정
- **확장성 테스트**: 5만원 → 5억원 자금 규모별 성능

```bash
# 성능 테스트 실행
python tests/run_tests.py --type performance

# 스트레스 테스트만 실행
python tests/run_tests.py --stress
```

## 🎯 주요 테스트 시나리오

### 💰 자금 규모별 확장성 테스트

```python
# 5가지 자금 규모에서 동일한 로직 검증
CAPITAL_SCENARIOS = [
    {'total_capital': 50000, 'name': '소액 투자'},      # 5만원
    {'total_capital': 500000, 'name': '중간 투자'},     # 50만원
    {'total_capital': 5000000, 'name': '대규모 투자'},   # 500만원
    {'total_capital': 50000000, 'name': '초대형 투자'},  # 5천만원
    {'total_capital': 500000000, 'name': '기관 수준'}    # 5억원
]
```

### 🎭 다중 전략 성능 비교

```python
# 3가지 리스크 전략 동시 테스트
STRATEGIES = ['low_risk', 'medium_risk', 'high_risk']

# 각 전략별 손절/익절, 포지션 수, 보유 시간 등 차별화
```

### 🚨 비상 상황 대응 테스트

```python
# 비상 정지 조건들
EMERGENCY_CONDITIONS = [
    'DAILY_LOSS_LIMIT',      # 일일 손실 한도 초과
    'CONSECUTIVE_LOSSES',    # 연속 손실
    'MARKET_CRASH',         # 시장 급락
    'API_CONNECTION_FAIL'   # API 연결 실패
]
```

## 📊 테스트 리포트

### 커버리지 리포트 생성

```bash
# HTML 커버리지 리포트 생성
python tests/run_tests.py --report

# 생성된 파일들:
# - tests/coverage_html/index.html (커버리지 리포트)
# - tests/report.html (테스트 결과 리포트)
# - tests/junit.xml (CI/CD용 XML 리포트)
```

### 성능 벤치마크

```bash
# 성능 지표 측정
python tests/run_tests.py --type performance --verbose

# 결과 예시:
# ✅ API 평균 응답시간: 0.234s (목표: <0.5s)
# ✅ 신호-주문 지연시간: 0.867s (목표: <1.0s)
# ✅ 동시 거래 처리량: 12.3 trades/s
# ✅ 메모리 사용량: 234MB (제한: 512MB)
```

## 🔧 테스트 환경 설정

### 환경 변수

테스트 실행 시 자동으로 설정되는 환경 변수:

```python
os.environ['TESTING'] = 'true'
os.environ['UPBIT_ACCESS_KEY'] = 'test_access_key'
os.environ['UPBIT_SECRET_KEY'] = 'test_secret_key'
```

### 모의 데이터 생성

```python
from tests.mock.upbit_mock_data import mock_data_generator

# 계좌 잔고 모의 데이터
balance_data = mock_data_generator.generate_account_balance(krw_balance=1000000)

# 실시간 시세 모의 데이터
ticker_data = mock_data_generator.generate_websocket_ticker('KRW-BTC')

# 주문 응답 모의 데이터
order_response = mock_data_generator.generate_order_response(order_data)
```

## ⚙️ 고급 테스트 옵션

### 병렬 테스트 실행

```bash
# CPU 코어 수만큼 병렬 실행
pytest -n auto tests/

# 4개 프로세스로 병렬 실행
pytest -n 4 tests/
```

### 특정 마커로 필터링

```bash
# WebSocket 관련 테스트만
python tests/run_tests.py --websocket

# API 관련 테스트만
python tests/run_tests.py --api

# 느린 테스트 제외
python tests/run_tests.py --skip-slow
```

### 디버깅 모드

```bash
# 실패 시 즉시 중단
pytest -x tests/

# 상세한 에러 정보 출력
pytest -vvv --tb=long tests/

# 특정 테스트만 디버깅
pytest -s tests/unit/test_upbit_api.py::TestUpbitAPI::test_get_accounts_success
```

## 📈 테스트 성과 목표

### 기술적 지표

- ✅ **코드 커버리지**: 80% 이상
- ✅ **테스트 성공률**: 95% 이상
- ✅ **평균 실행시간**: 단위 테스트 < 30초, 전체 < 5분

### 성능 지표

- ✅ **API 응답시간**: 평균 < 500ms, 95% < 1초
- ✅ **신호-주문 지연**: 평균 < 800ms, 95% < 1.2초
- ✅ **메모리 사용량**: 평균 < 300MB, 최대 < 512MB
- ✅ **CPU 사용률**: 평균 < 20%, 최대 < 50%

### 안정성 지표

- ✅ **시스템 가동률**: 99% 이상
- ✅ **오류 복구 시간**: 평균 < 2초
- ✅ **연속 운영 시간**: 24시간 이상 무장애

## 🚀 CI/CD 통합

### GitHub Actions 예시

```yaml
name: 테스트 실행
on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    - name: Python 설정
      uses: actions/setup-python@v4
      with:
        python-version: '3.9'
    - name: 의존성 설치
      run: pip install -r tests/requirements.txt
    - name: 테스트 실행
      run: python tests/run_tests.py --report
    - name: 커버리지 업로드
      uses: codecov/codecov-action@v3
```

## 📞 문제 해결

### 자주 발생하는 문제

1. **pytest를 찾을 수 없음**
   ```bash
   pip install pytest pytest-asyncio pytest-mock
   ```

2. **모듈 import 오류**
   ```bash
   export PYTHONPATH="${PYTHONPATH}:$(pwd)/backend/src"
   ```

3. **비동기 테스트 실행 오류**
   ```bash
   pip install pytest-asyncio
   ```

### 테스트 환경 확인

```bash
# 테스트 환경 상태 확인
python tests/run_tests.py --check-env

# 결과 예시:
# 🔍 테스트 환경 확인 중...
#   ✅ Python 3.9.7
#   ✅ pytest 7.4.0
#   ✅ 필수 패키지 모두 설치됨
#   ✅ 테스트 디렉터리 구조 정상
```

## 📚 추가 리소스

- **pytest 공식 문서**: https://docs.pytest.org/
- **업비트 API 문서**: https://docs.upbit.com/
- **비동기 테스트 가이드**: https://pytest-asyncio.readthedocs.io/

---

**이 테스트 시스템은 업비트 자동투자봇의 안정성과 성능을 보장하기 위해 설계되었습니다. 새로운 기능 추가 시 해당하는 테스트도 함께 작성해주세요.**