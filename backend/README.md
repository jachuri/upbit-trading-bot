# 업비트 초단타 자동투자봇 Backend

업비트 거래소 API를 활용한 고성능 자동거래 시스템입니다.

## 🚀 주요 기능

### 거래 시스템
- **5개 주요 코인 동시 모니터링**: BTC, ETH, XRP, SOL, ADA
- **실시간 시장 데이터 처리**: 0.1초 간격 업데이트
- **1초 이내 주문 실행**: 초단타 거래 최적화
- **비동기 처리**: 고성능 병렬 처리

### 기술적 분석
- **RSI**: 과매수/과매도 구간 분석
- **MACD**: 추세 전환 신호 감지
- **볼린저 밴드**: 변동성 기반 매매 신호
- **이동평균선**: 단기/장기 트렌드 분석

### 리스크 관리
- **3단계 리스크 레벨**: LOW, MEDIUM, HIGH
- **자금 관리**: 5만원 → 5억원 스케일링 지원
- **손절매/익절매**: 자동 리스크 관리
- **포지션 크기 조절**: 신호 신뢰도 기반

### 실시간 통신
- **WebSocket**: 실시간 데이터 스트리밍
- **REST API**: RESTful 인터페이스
- **실시간 알림**: 거래 체결 및 시스템 상태

## 📋 시스템 요구사항

### Python 환경
- Python 3.11+
- Poetry 또는 pip로 의존성 관리

### 외부 서비스
- Redis (선택사항, 캐싱용)
- PostgreSQL (선택사항, 데이터 저장용)

### 업비트 API 키
- 업비트 거래소 API 키 필요
- 조회, 주문 권한 설정

## 🛠 설치 및 실행

### 1. 저장소 클론
```bash
git clone <repository-url>
cd backend
```

### 2. 환경 설정
```bash
# 환경 변수 파일 생성
cp .env.example .env

# 업비트 API 키 설정
# .env 파일에서 UPBIT_ACCESS_KEY, UPBIT_SECRET_KEY 설정
```

### 3. 의존성 설치
```bash
# pip 사용
pip install -r requirements.txt

# 또는 Poetry 사용
poetry install
```

### 4. 애플리케이션 실행
```bash
# 직접 실행
python run.py

# 또는
python -m uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
```

### 5. Docker 사용 (권장)
```bash
# Docker Compose로 실행 (Redis 포함)
docker-compose up -d

# 개별 빌드 및 실행
docker build -t upbit-bot .
docker run -p 8000:8000 upbit-bot
```

## 📚 API 문서

서버 실행 후 다음 주소에서 API 문서 확인 가능:
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### 주요 엔드포인트

#### 거래 관련
- `POST /api/v1/trading/start` - 자동거래 시작
- `POST /api/v1/trading/stop` - 자동거래 중지
- `GET /api/v1/trading/status` - 거래 상태 조회
- `POST /api/v1/trading/order` - 수동 주문 실행

#### 데이터 조회
- `GET /api/v1/trading/portfolio` - 포트폴리오 조회
- `GET /api/v1/trading/market-data` - 시장 데이터 조회
- `GET /api/v1/trading/indicators` - 기술적 지표 조회
- `GET /api/v1/trading/signals/{symbol}` - 거래 신호 조회

#### 리스크 관리
- `GET /api/v1/trading/risk-metrics` - 리스크 메트릭 조회
- `POST /api/v1/trading/risk-level` - 리스크 레벨 변경

### WebSocket 연결
```javascript
// WebSocket 연결
const ws = new WebSocket('ws://localhost:8000/ws');

// 채널 구독
ws.send(JSON.stringify({
  type: 'subscribe',
  channel: 'market_data'
}));
```

#### 사용 가능한 채널
- `market_data` - 실시간 시장 데이터
- `trading_signals` - 거래 신호
- `portfolio_updates` - 포트폴리오 업데이트
- `order_updates` - 주문 상태 업데이트
- `system_status` - 시스템 상태

## ⚙️ 설정

### 환경 변수 설정

#### 업비트 API
```env
UPBIT_ACCESS_KEY=your_access_key_here
UPBIT_SECRET_KEY=your_secret_key_here
UPBIT_SANDBOX=true  # 테스트용, 실거래시 false
```

#### 리스크 관리
```env
INITIAL_BALANCE=50000.0        # 초기 자금 (KRW)
MAX_BALANCE=500000000.0        # 목표 금액 (5억원)
```

#### 기술적 지표
```env
RSI_PERIOD=14                  # RSI 기간
RSI_OVERSOLD=30.0             # RSI 과매도 기준
RSI_OVERBOUGHT=70.0           # RSI 과매수 기준

MACD_FAST=12                  # MACD 빠른 EMA
MACD_SLOW=26                  # MACD 느린 EMA
MACD_SIGNAL=9                 # MACD 시그널

BB_PERIOD=20                  # 볼린저 밴드 기간
BB_STD=2.0                    # 볼린저 밴드 표준편차
```

### 리스크 레벨 설정

#### LOW (안전)
- 최대 포지션: 10%
- 일일 손실 한도: 2%
- 손절매: 1%
- 익절매: 2%

#### MEDIUM (중간)
- 최대 포지션: 20%
- 일일 손실 한도: 5%
- 손절매: 2%
- 익절매: 4%

#### HIGH (공격적)
- 최대 포지션: 40%
- 일일 손실 한도: 10%
- 손절매: 3%
- 익절매: 6%

## 🧪 테스트

### 단위 테스트 실행
```bash
# pytest 실행
pytest tests/ -v

# 커버리지 포함
pytest tests/ --cov=src --cov-report=html
```

### 거래소 연결 테스트
```bash
# 헬스 체크
curl http://localhost:8000/health

# 거래소 상태 확인
curl http://localhost:8000/api/v1/trading/status
```

## 📊 모니터링

### 로그 확인
```bash
# 실시간 로그
tail -f logs/trading_bot.log

# 에러 로그만
tail -f logs/errors.log
```

### 성능 메트릭
- 평균 주문 실행 시간: 목표 1초 이내
- 시장 데이터 업데이트: 0.1초 간격
- WebSocket 지연시간: 50ms 이하

## ⚠️ 주의사항

### 보안
1. **API 키 보안**: 절대로 코드에 하드코딩하지 말 것
2. **환경변수 사용**: .env 파일로 민감 정보 관리
3. **HTTPS 사용**: 프로덕션에서는 HTTPS 필수

### 거래 위험
1. **샌드박스 테스트**: 실거래 전 충분한 테스트
2. **소액 테스트**: 처음에는 작은 금액으로 시작
3. **리스크 관리**: 손실 한도 준수

### 기술적 위험
1. **API 레이트 리미트**: 업비트 API 제한 준수
2. **네트워크 연결**: 안정적인 인터넷 연결 필요
3. **시스템 모니터링**: 24/7 운영시 모니터링 필수

## 🔧 트러블슈팅

### 일반적인 문제

#### 거래소 연결 실패
```bash
# API 키 확인
# .env 파일의 UPBIT_ACCESS_KEY, UPBIT_SECRET_KEY 점검

# 네트워크 연결 확인
curl https://api.upbit.com/v1/market/all
```

#### TA-Lib 설치 오류
```bash
# Windows
# https://www.lfd.uci.edu/~gohlke/pythonlibs/#ta-lib
# 에서 whl 파일 다운로드 후 설치

# Linux/macOS
sudo apt-get install libta-lib-dev  # Ubuntu
brew install ta-lib                  # macOS
```

#### 메모리 부족
```bash
# Docker 메모리 증가
docker run -m 2g -p 8000:8000 upbit-bot
```

## 📞 지원

- **버그 리포트**: GitHub Issues
- **기능 요청**: GitHub Discussions
- **보안 문제**: 비공개로 보고

## 📄 라이선스

MIT License - 자세한 내용은 LICENSE 파일 참조

## 🚨 면책 조항

이 소프트웨어는 교육 및 연구 목적으로 제공됩니다. 실제 거래로 인한 손실에 대해서는 책임지지 않습니다. 투자는 본인의 책임하에 진행하시기 바랍니다.