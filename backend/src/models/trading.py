"""
거래 관련 데이터 모델
"""
from pydantic import BaseModel, Field
from enum import Enum
from datetime import datetime
from typing import Optional, Dict, Any
from decimal import Decimal


class RiskLevel(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


class OrderSide(str, Enum):
    BUY = "buy"
    SELL = "sell"


class OrderStatus(str, Enum):
    PENDING = "pending"
    FILLED = "filled"
    CANCELLED = "cancelled"
    PARTIAL = "partial"
    FAILED = "failed"


class TradingSignal(BaseModel):
    """거래 신호 모델"""
    symbol: str = Field(..., description="거래 심볼 (예: BTC/KRW)")
    side: OrderSide = Field(..., description="매수/매도")
    price: Decimal = Field(..., description="거래 가격")
    quantity: Decimal = Field(..., description="거래 수량")
    confidence: float = Field(..., ge=0, le=1, description="신호 신뢰도")
    indicators: Dict[str, float] = Field(default_factory=dict, description="기술적 지표값")
    timestamp: datetime = Field(default_factory=datetime.now, description="신호 생성 시간")


class OrderRequest(BaseModel):
    """주문 요청 모델"""
    symbol: str = Field(..., description="거래 심볼")
    side: OrderSide = Field(..., description="매수/매도")
    amount: Decimal = Field(..., gt=0, description="주문 금액 (KRW)")
    price: Optional[Decimal] = Field(None, description="지정가 (None이면 시장가)")
    risk_level: RiskLevel = Field(default=RiskLevel.LOW, description="리스크 레벨")


class OrderResponse(BaseModel):
    """주문 응답 모델"""
    order_id: str = Field(..., description="주문 ID")
    symbol: str = Field(..., description="거래 심볼")
    side: OrderSide = Field(..., description="매수/매도")
    amount: Decimal = Field(..., description="주문 금액")
    price: Optional[Decimal] = Field(None, description="주문 가격")
    status: OrderStatus = Field(..., description="주문 상태")
    timestamp: datetime = Field(default_factory=datetime.now, description="주문 시간")
    filled_amount: Decimal = Field(default=Decimal("0"), description="체결 금액")
    fee: Decimal = Field(default=Decimal("0"), description="수수료")


class Portfolio(BaseModel):
    """포트폴리오 모델"""
    total_krw: Decimal = Field(..., description="총 KRW 잔고")
    available_krw: Decimal = Field(..., description="사용 가능한 KRW")
    positions: Dict[str, Decimal] = Field(default_factory=dict, description="코인별 보유량")
    total_value: Decimal = Field(..., description="총 평가액")
    daily_pnl: Decimal = Field(default=Decimal("0"), description="일일 손익")
    daily_pnl_pct: float = Field(default=0.0, description="일일 수익률(%)")
    risk_level: RiskLevel = Field(default=RiskLevel.LOW, description="현재 리스크 레벨")


class MarketData(BaseModel):
    """시장 데이터 모델"""
    symbol: str = Field(..., description="거래 심볼")
    price: Decimal = Field(..., description="현재 가격")
    volume: Decimal = Field(..., description="24시간 거래량")
    change_24h: float = Field(..., description="24시간 변동률(%)")
    high_24h: Decimal = Field(..., description="24시간 최고가")
    low_24h: Decimal = Field(..., description="24시간 최저가")
    timestamp: datetime = Field(default_factory=datetime.now, description="데이터 시간")


class TechnicalIndicators(BaseModel):
    """기술적 지표 모델"""
    symbol: str = Field(..., description="거래 심볼")
    rsi: float = Field(..., description="RSI 지표")
    macd: float = Field(..., description="MACD 값")
    macd_signal: float = Field(..., description="MACD 시그널")
    bb_upper: Decimal = Field(..., description="볼린저 밴드 상단")
    bb_middle: Decimal = Field(..., description="볼린저 밴드 중간")
    bb_lower: Decimal = Field(..., description="볼린저 밴드 하단")
    sma_20: Decimal = Field(..., description="20일 이동평균")
    sma_50: Decimal = Field(..., description="50일 이동평균")
    timestamp: datetime = Field(default_factory=datetime.now, description="지표 계산 시간")


class RiskManagement(BaseModel):
    """리스크 관리 설정 모델"""
    risk_level: RiskLevel = Field(..., description="리스크 레벨")
    max_position_size_pct: float = Field(..., description="최대 포지션 비율(%)")
    max_daily_loss_pct: float = Field(..., description="일일 최대 손실률(%)")
    stop_loss_pct: float = Field(..., description="손절매 비율(%)")
    take_profit_pct: float = Field(..., description="익절매 비율(%)")
    max_open_positions: int = Field(..., description="최대 동시 포지션 수")


class TradingStats(BaseModel):
    """거래 통계 모델"""
    total_trades: int = Field(default=0, description="총 거래 수")
    winning_trades: int = Field(default=0, description="수익 거래 수")
    losing_trades: int = Field(default=0, description="손실 거래 수")
    win_rate: float = Field(default=0.0, description="승률(%)")
    total_profit: Decimal = Field(default=Decimal("0"), description="총 수익")
    total_loss: Decimal = Field(default=Decimal("0"), description="총 손실")
    net_profit: Decimal = Field(default=Decimal("0"), description="순수익")
    max_drawdown: Decimal = Field(default=Decimal("0"), description="최대 드로다운")
    sharpe_ratio: float = Field(default=0.0, description="샤프 비율")
    avg_trade_duration: float = Field(default=0.0, description="평균 거래 지속시간(분)")