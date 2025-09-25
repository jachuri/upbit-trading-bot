# 업비트 자동거래 봇 빠른 시작 가이드

## 🚀 3분 만에 시작하기

### 1단계: 환경 설정
```bash
# .env 파일 생성
cp .env.example .env

# API 키 설정 (.env 파일 편집)
UPBIT_ACCESS_KEY=your_upbit_access_key
UPBIT_SECRET_KEY=your_upbit_secret_key
UPBIT_SANDBOX=true  # 테스트용
```

### 2단계: 실행
```bash
# Windows
start.bat

# Linux/macOS
./start.sh

# 또는 직접
python run.py
```

### 3단계: 테스트
```bash
# 브라우저에서 접속
http://localhost:8000

# API 문서 확인
http://localhost:8000/docs

# 헬스 체크
curl http://localhost:8000/health
```

## ⚡ 핵심 기능 사용법

### 자동거래 시작/중지
```bash
# 시작
curl -X POST http://localhost:8000/api/v1/trading/start

# 중지
curl -X POST http://localhost:8000/api/v1/trading/stop

# 상태 확인
curl http://localhost:8000/api/v1/trading/status
```

### 실시간 데이터 확인 (WebSocket)
```javascript
const ws = new WebSocket('ws://localhost:8000/ws');

// 시장 데이터 구독
ws.send(JSON.stringify({
  type: 'subscribe',
  channel: 'market_data'
}));

ws.onmessage = (event) => {
  const data = JSON.parse(event.data);
  console.log('실시간 데이터:', data);
};
```

## 📊 주요 모니터링 포인트

1. **거래 상태**: `/api/v1/trading/status`
2. **포트폴리오**: `/api/v1/trading/portfolio`
3. **리스크 메트릭**: `/api/v1/trading/risk-metrics`
4. **거래 신호**: `/api/v1/trading/signals/BTC/KRW`

## ⚠️ 중요 주의사항

1. **반드시 SANDBOX 모드로 테스트 먼저!**
2. **실거래시 소액으로 시작**
3. **API 키 노출 금지**
4. **손실 한도 준수**

## 🆘 문제 해결

- **연결 실패**: API 키 및 네트워크 확인
- **TA-Lib 오류**: README.md의 설치 가이드 참조
- **로그 확인**: `logs/trading_bot.log` 파일 확인

## 📞 지원

- 버그 리포트: GitHub Issues
- 사용법 문의: README.md 참조