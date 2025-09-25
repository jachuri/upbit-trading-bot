# 프로젝트 세션 컨텍스트 활성화 완료

## 📋 프로젝트 개요

**업비트 초단타 자동투자봇** - 확장 가능한 스캘핑 트레이딩 시스템 (5만원 → 5억원)

### 🎯 핵심 특징
- **🔄 확장 가능한 자금 관리**: 5만원 → 5억원 자동 스케일링
- **⚡ 실시간 처리**: 1초 이내 거래 실행
- **📊 3단계 리스크 전략**: 로우/미디엄/하이리스크 선택 가능
- **💰 5개 코인 동시 모니터링**: BTC, ETH, XRP, SOL, ADA
- **🎛️ 실시간 컨트롤**: Qwik Framework 기반 대시보드

## 🏗️ 시스템 아키텍처

### 백엔드 (거래 엔진)
- **Python 3.9+ with FastAPI**
- **WebSocket 실시간 통신**
- **ccxt, pyupbit (업비트 API)**
- **pandas, TA-Lib (기술적 분석)**
- **SQLite (로컬 데이터 저장)**

### 프론트엔드 (대시보드)
- **Qwik Framework (초고속 로딩)**
- **TypeScript**
- **TailwindCSS**
- **Recharts (실시간 차트)**

## 📊 현재 프로젝트 상태

### ✅ 구현된 기능
- Paper trading 모드 동작 중
- 거래 엔진 초기화 및 로깅 시스템
- 5개 코인 모니터링 (KRW-BTC, KRW-ETH, KRW-XRP, KRW-SOL, KRW-ADA)
- 기본 거래 실행 로직

### ⚠️ 확인된 이슈
- 시장 데이터 업데이트 에러: `'NoneType' object is not subscriptable`
- ticker 데이터 유효성 검증 필요
- API 연결 안정성 개선 필요

### 🔍 Context7 최신 기술 분석 결과

#### 즉시 적용 가능한 개선사항
1. **python-upbit-api로 마이그레이션** - `Remaining-Req` 헤더 모니터링 활용
2. **FastAPI WebSocket 구현** - 실시간 데이터 처리 효율성 극대화
3. **pandas-ta 최신 버전 적용** - 150+ 기술적 지표 활용
4. **자동 손절/익절 시스템 구축** - 리스크 관리 자동화

## 📁 프로젝트 구조

```
업비트 초단타 자동투자봇/
├── backend/                 # Python 거래 엔진
│   ├── core/               # 핵심 거래 로직
│   ├── api/                # REST API 엔드포인트
│   ├── src/                # 소스 코드 (새 구조)
│   └── utils/              # 유틸리티 함수들
├── frontend/               # Qwik 실시간 대시보드
├── config/                 # 설정 파일들
├── tests/                  # 테스트 코드
├── docs/                   # 문서화
├── logs/                   # 로그 파일들
└── data/                   # 데이터베이스 및 백업
```

## 🚀 빠른 실행 명령어

### Make 명령어
```bash
make help          # 사용 가능한 명령어 표시
make install       # 개발 환경 설정
make run           # 백엔드 + 프론트엔드 동시 실행
make test          # 전체 테스트 실행
make docker-up     # Docker Compose로 전체 시스템 실행
```

### 개별 실행
```bash
# 백엔드 서버 실행
cd backend && python main.py

# 프론트엔드 개발 서버 실행
cd frontend && npm run dev
```

## 💰 리스크 관리 전략

### 🟢 로우리스크 전략 (안전 우선)
- 손절매: 2%, 익절: 4% (1:2 비율)
- 최대 보유시간: 3분
- 동시 포지션: 최대 2개

### 🟡 미디엄리스크 전략 (균형)
- 손절매: 3%, 익절: 6% (1:2 비율)
- 최대 보유시간: 5분
- 동시 포지션: 최대 3개

### 🔴 하이리스크 전략 (공격적)
- 손절매: 5%, 익절: 10% (1:2 비율)
- 최대 보유시간: 10분
- 동시 포지션: 최대 5개

## 🔧 환경 설정

### API 키 설정 (.env)
```env
UPBIT_ACCESS_KEY=8VuiNrWUXxHC1ptyUrRdEpc3qOEpDS4MPYIM7bnC
UPBIT_SECRET_KEY=e4ZmcBy54jzZB1Yb6wRrYKtol9Dra7o8dxRJno13
TRADING_MODE=paper  # paper | live
```

### 서버 설정
- **백엔드 포트**: 3000 (FastAPI), 8080 (WebSocket)
- **프론트엔드 포트**: 5173 (Qwik dev server)
- **데이터베이스**: SQLite (./data/trading_bot.db)

## 📊 성능 목표

- **시스템 안정성**: 99% 이상 업타임
- **응답 속도**: 평균 지연시간 500ms 이하
- **메모리 사용량**: 512MB 이하
- **CPU 사용률**: 평균 30% 이하

## 🔒 보안 및 안전장치

### 비상 정지 조건
- 일일 손실 한도 10% 초과
- 연속 5회 손실
- API 연결 장애 발생
- 시스템 리소스 부족

### 안전장치
- 5% 비상 자금 보유
- 실시간 포지션 모니터링
- 자동 손절/익절 주문
- 다중 레벨 리스크 제한

## 📋 현재 세션 정보

- **로드 시간**: 2025-09-24 16:15
- **프로젝트 모드**: development (paper trading)
- **모니터링 상태**: 활성화
- **최근 거래 로그**: 2025-09-24 16:10:51 (Paper trades 실행됨)

---

**⚠️ 면책 조언**: 이 시스템은 투자 손실 위험을 완전히 제거할 수 없습니다. 사용자는 자신의 판단과 책임하에 시스템을 운영해야 합니다.