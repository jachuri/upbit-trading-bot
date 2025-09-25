# 업비트 Paper Trading 모드 설정 가이드

## 🎯 개요

CCXT 라이브러리에서 업비트는 sandbox URL을 지원하지 않아 "NotSupported: upbit does not have a sandbox URL" 오류가 발생합니다. 이를 해결하기 위해 독립적인 Paper Trading 시뮬레이션 시스템을 구현했습니다.

## 🔧 주요 변경사항

### 1. TradingEngine 클래스 수정 (C:\Project\Upbit_test\backend\core\trading_engine.py)

#### ✅ 새로 추가된 기능:
- **Paper Trading 모드 분리**: `trading_mode` 속성으로 paper/live 모드 구분
- **시뮬레이션 잔고 관리**: `paper_balance`와 `paper_holdings`로 가상 자산 관리
- **모의 시장 데이터**: `_generate_mock_market_data()` 함수로 실시간 가격 시뮬레이션
- **가상 거래 실행**: `_execute_paper_trade()`와 `_execute_paper_close()` 함수

#### 🔄 수정된 함수들:
```python
# 초기화 함수 - sandbox 모드 제거
async def initialize(self):
    if self.trading_mode == 'paper':
        # API 키 없이도 작동 가능
        self.exchange = ccxt.upbit({'enableRateLimit': True})
    else:
        # Live 모드에서만 API 키 필요
        if not settings.UPBIT_ACCESS_KEY:
            raise ValueError("Live trading 모드에는 API 키가 필요합니다")

# 시장 데이터 업데이트 - Paper 모드에서는 모의 데이터 사용
async def _update_market_data(self, coin: str):
    if self.trading_mode == 'paper':
        self._generate_mock_market_data(coin)  # 시뮬레이션 데이터
    else:
        # 실제 API 호출
```

### 2. 설정 파일 수정 (C:\Project\Upbit_test\config\settings.py)

```python
# API 키를 선택사항으로 변경 (Paper trading에서는 불필요)
UPBIT_ACCESS_KEY: str = Field(default="", env="UPBIT_ACCESS_KEY")
UPBIT_SECRET_KEY: str = Field(default="", env="UPBIT_SECRET_KEY")
```

### 3. Paper Trading 시뮬레이션 시스템

#### 💰 가상 잔고 관리
```python
# 초기 설정
self.paper_balance = {
    'KRW': {'total': 1000000, 'free': 1000000, 'used': 0}
}
self.paper_holdings = {}  # 코인별 보유량
```

#### 📊 모의 시장 데이터
- **코인별 기본 가격**: BTC(8,200만원), ETH(350만원), XRP(750원) 등
- **실시간 변동성**: ±2% 범위의 랜덤 가격 변동
- **호가 스프레드**: 0.1% 내외의 매수/매도 호가
- **OHLCV 데이터**: 50분간의 1분봉 모의 데이터

#### 🔄 가상 거래 실행
```python
def _execute_paper_trade(self, coin, side, quantity, price, position_size):
    """Paper trading 주문 실행"""
    if side == "BUY":
        # KRW 잔고 차감, 코인 보유량 증가
        self.paper_balance['KRW']['free'] -= position_size
        self.paper_holdings[coin] += quantity
    elif side == "SELL":
        # 코인 보유량 차감, KRW 잔고 증가
        self.paper_holdings[coin] -= quantity
        self.paper_balance['KRW']['free'] += (quantity * price)
```

## 🧪 테스트 결과

테스트 파일: `C:\Project\Upbit_test\tests\test_trading_engine_paper.py`

```
============================================================
테스트 결과 요약
============================================================
✅ 통과: 3/3
❌ 실패: 0/3

🎉 모든 테스트가 성공적으로 완료되었습니다!
```

### 테스트 케이스:
1. **초기화 테스트**: Paper trading 모드 정상 초기화 ✅
2. **시장 데이터 테스트**: 모의 가격 데이터 정상 생성 ✅
3. **거래 시뮬레이션 테스트**: 가상 매수/매도 정상 실행 ✅

## 🚀 사용법

### Paper Trading 모드 실행
```bash
# .env 파일에서 설정
TRADING_MODE=paper

# 또는 환경 변수로 설정
export TRADING_MODE=paper
python main.py
```

### Live Trading 모드 실행
```bash
# .env 파일에서 설정 (API 키 필수)
TRADING_MODE=live
UPBIT_ACCESS_KEY=your_access_key
UPBIT_SECRET_KEY=your_secret_key

python main.py
```

## 📋 주요 장점

1. **API 키 불필요**: Paper trading 모드에서는 실제 API 키 없이 테스트 가능
2. **완전한 시뮬레이션**: 실제 거래와 동일한 로직으로 가상 거래 실행
3. **안전한 테스트**: 실제 자금 손실 위험 없이 전략 검증 가능
4. **실시간 변동성**: 현실적인 가격 변동으로 전략 테스트
5. **완전한 로깅**: 모든 거래 과정이 로그로 기록

## ⚠️ 주의사항

1. Paper trading 데이터는 실제 시장 데이터와 다를 수 있습니다
2. 슬리피지, 체결 지연 등 실제 거래의 복잡성이 반영되지 않습니다
3. Live 모드로 전환하기 전 충분한 Paper trading 테스트를 권장합니다

## 🔍 로그 예시

```
[INFO] 📝 Paper trading 모드로 초기화
[INFO] 💰 현재 잔고: 1,000,000원 (paper 모드)
[INFO] 📝 PAPER BUY: KRW-BTC 0.000600 @ 83,275,708원
[INFO] 📝 PAPER SELL: KRW-BTC 0.000600 @ 84,941,222원
[INFO] ✅ KRW-BTC 포지션 청산 완료: TAKE_PROFIT | PnL: +1,000원
```

이제 업비트 자동투자봇이 CCXT sandbox 문제 없이 Paper trading 모드에서 정상적으로 작동합니다!