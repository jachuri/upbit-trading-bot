# 업비트 자동투자봇 실시간 대시보드

Qwik Framework 기반으로 개발된 업비트 자동투자봇의 실시간 모니터링 및 제어 대시보드입니다.

## 🚀 주요 기능

### 📊 실시간 데이터 모니터링
- WebSocket을 통한 실시간 가격 데이터 수신
- 5개 주요 암호화폐(BTC, ETH, XRP, SOL, ADA) 현황 표시
- 실시간 차트 및 거래량 표시

### 💼 포트폴리오 관리
- 총 자산 및 수익률 실시간 추적
- 코인별 보유 현황 및 손익 분석
- 투자 성과 시각화

### ⚙️ 리스크 전략 관리
- 3단계 리스크 전략 (안전/균형/공격)
- 전략별 설정값 실시간 조정
- 전략 변경 시 즉시 적용

### 🎮 실시간 제어 시스템
- 봇 시작/정지 원클릭 제어
- 전체 포지션 긴급 청산 기능
- 안전장치 및 확인 절차

### 📈 트레이딩 로그
- 실시간 거래 내역 표시
- 거래 성공률 및 통계 분석
- 필터링 및 검색 기능

## 🛠️ 기술 스택

- **Frontend Framework**: Qwik v1.4.5
- **Styling**: TailwindCSS v3.4.1
- **Language**: TypeScript v5.4.2
- **Real-time Communication**: WebSocket API
- **Build Tool**: Vite v5.1.4
- **Charts**: HTML5 Canvas (커스텀 구현)

## 📁 프로젝트 구조

```
frontend/src/
├── components/          # 재사용 가능한 컴포넌트들
│   ├── header/         # 대시보드 헤더
│   ├── risk-strategy/  # 리스크 전략 선택기
│   ├── coin-cards/     # 코인 현황 카드들
│   ├── control-panel/  # 봇 제어 패널
│   ├── trade-log/      # 거래 로그 테이블
│   ├── chart/          # 실시간 차트 컴포넌트
│   └── router-head/    # HTML head 관리
├── lib/                # 유틸리티 및 서비스
│   ├── websocket.ts    # WebSocket 관리 서비스
│   └── utils.ts        # 공통 유틸리티 함수
├── types/              # TypeScript 타입 정의
├── routes/             # 페이지 라우트
└── styles/             # 전역 스타일
```

## 🚀 개발 및 실행

### 개발 서버 시작
```bash
cd frontend
npm install
npm run dev
```

### 프로덕션 빌드
```bash
npm run build
npm run preview
```

### 코드 품질 검사
```bash
npm run lint
npm run fmt
```

## 🔧 환경 설정

### WebSocket 연결 설정
`src/lib/websocket.ts` 파일에서 WebSocket 서버 주소를 설정합니다:

```typescript
export const wsService = new WebSocketService(
  process.env.NODE_ENV === 'production'
    ? 'wss://your-domain.com/ws'
    : 'ws://localhost:8080/ws'
);
```

### 환경 변수
```env
# WebSocket 서버 주소
VITE_WS_URL=ws://localhost:8080/ws

# API 서버 주소
VITE_API_URL=http://localhost:8080/api
```

## 📱 반응형 디자인

모든 컴포넌트는 반응형으로 설계되어 다양한 화면 크기에서 최적화된 경험을 제공합니다:

- **Desktop**: 풀 피처 대시보드 레이아웃
- **Tablet**: 2열 그리드 레이아웃
- **Mobile**: 1열 스택 레이아웃

## 🔐 보안 고려사항

- WebSocket 연결 재시도 로직 구현
- 민감한 정보는 환경 변수로 관리
- CSRF 및 XSS 보호 적용
- API 키 노출 방지

## 📊 성능 최적화

- Qwik의 점진적 하이드레이션 활용
- 컴포넌트별 지연 로딩 구현
- WebSocket 연결 풀링 및 재사용
- 차트 렌더링 최적화 (Canvas 사용)

## 🧪 테스트

```bash
# 단위 테스트
npm run test

# E2E 테스트
npm run test:e2e

# 커버리지 리포트
npm run test:coverage
```

## 🚀 배포

### Vercel 배포
```bash
npm run build
vercel --prod
```

### Docker 배포
```bash
docker build -t upbit-dashboard .
docker run -p 3000:3000 upbit-dashboard
```

## 📝 주요 특징

### 실시간 성능
- WebSocket 연결 자동 재시도
- 연결 상태 모니터링
- 데이터 손실 방지

### 사용자 경험
- 직관적인 인터페이스
- 반응형 디자인
- 접근성 준수 (WCAG 2.1 AA)

### 개발자 경험
- TypeScript 완전 지원
- 컴포넌트 기반 아키텍처
- 핫 리로드 개발 환경

## 🤝 기여하기

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 라이선스

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## ⚠️ 면책 조항

본 소프트웨어는 투자 참고용으로만 제공됩니다.
가상자산 투자는 원금 손실의 위험이 있으며, 투자 결정은 본인의 판단과 책임하에 이루어져야 합니다.