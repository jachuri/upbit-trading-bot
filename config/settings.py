"""
업비트 초단타 자동투자봇 설정 파일
확장 가능한 자금 관리 시스템 (5만원 → 5억원)
"""

import os
from typing import Dict, Any
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """애플리케이션 전체 설정"""

    # API 설정 (paper trading 모드에서는 선택사항)
    UPBIT_ACCESS_KEY: str = Field(default="", env="UPBIT_ACCESS_KEY")
    UPBIT_SECRET_KEY: str = Field(default="", env="UPBIT_SECRET_KEY")
    UPBIT_REST_URL: str = Field(default="https://api.upbit.com", env="UPBIT_REST_URL")
    UPBIT_WEBSOCKET_URL: str = Field(default="wss://api.upbit.com/websocket/v1", env="UPBIT_WEBSOCKET_URL")

    # 애플리케이션 설정
    APP_ENV: str = Field(default="development", env="APP_ENV")
    APP_DEBUG: bool = Field(default=True, env="APP_DEBUG")
    APP_PORT: int = Field(default=8000, env="APP_PORT")
    WS_PORT: int = Field(default=8080, env="WS_PORT")

    # 데이터베이스 설정
    DB_PATH: str = Field(default="./data/trading_bot.db", env="DB_PATH")

    # 로그 설정
    LOG_LEVEL: str = Field(default="INFO", env="LOG_LEVEL")
    LOG_PATH: str = Field(default="./logs", env="LOG_PATH")

    # 트레이딩 기본 설정
    TRADING_MODE: str = Field(default="paper", env="TRADING_MODE")  # paper | live
    MIN_ORDER_AMOUNT: int = Field(default=10000, env="MIN_ORDER_AMOUNT")
    EMERGENCY_RESERVE_RATIO: float = Field(default=0.05, env="EMERGENCY_RESERVE_RATIO")

    # 백테스팅 설정
    BACKTEST_START_DATE: str = Field(default="2024-01-01", env="BACKTEST_START_DATE")
    BACKTEST_END_DATE: str = Field(default="2024-12-31", env="BACKTEST_END_DATE")

    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"  # 추가 필드 무시


# 확장 가능한 자금 관리 설정 (PRD 요구사항)
SCALABLE_CAPITAL_MANAGER = {
    "MIN_ORDER_AMOUNT": 10000,       # 최소 투자금액 1만원 고정
    "EMERGENCY_RESERVE_RATIO": 0.05, # 5% 비상 자금
    "COIN_ALLOCATION": {             # 코인별 가중치
        "KRW-BTC": 0.25,            # 25% - 최고 안정성
        "KRW-ETH": 0.25,            # 25% - 높은 안정성
        "KRW-XRP": 0.20,            # 20% - 높은 유동성
        "KRW-SOL": 0.15,            # 15% - 중간 리스크
        "KRW-ADA": 0.15,            # 15% - 중간 리스크
    },
    "SCALING_TIERS": {
        "SMALL": {"min": 50000, "max": 500000},      # 5만원 - 50만원
        "MEDIUM": {"min": 500001, "max": 5000000},   # 50만원 - 500만원
        "LARGE": {"min": 5000001, "max": 50000000},  # 500만원 - 5천만원
        "ENTERPRISE": {"min": 50000001, "max": 500000000}  # 5천만원 - 5억원
    }
}

# 3단계 적응형 전략 (PRD 요구사항)
RISK_STRATEGIES = {
    "LOW_RISK": {
        "name": "로우리스크 전략",
        "stop_loss_percent": 2,      # 손절매 2%
        "take_profit_percent": 4,    # 익절 4% (1:2 비율)
        "max_hold_minutes": 3,       # 최대 보유시간 3분
        "rsi_range": {"min": 30, "max": 70},  # RSI 범위 30-70
        "max_positions": 2,          # 동시 포지션 최대 2개
        "risk_level": 0.3,
        "color": "green"
    },
    "MEDIUM_RISK": {
        "name": "미디엄리스크 전략",
        "stop_loss_percent": 3,      # 손절매 3%
        "take_profit_percent": 6,    # 익절 6% (1:2 비율)
        "max_hold_minutes": 5,       # 최대 보유시간 5분
        "rsi_range": {"min": 25, "max": 75},  # RSI 범위 25-75
        "max_positions": 3,          # 동시 포지션 최대 3개
        "risk_level": 0.5,
        "color": "yellow"
    },
    "HIGH_RISK": {
        "name": "하이리스크 전략",
        "stop_loss_percent": 5,      # 손절매 5%
        "take_profit_percent": 10,   # 익절 10% (1:2 비율)
        "max_hold_minutes": 10,      # 최대 보유시간 10분
        "rsi_range": {"min": 20, "max": 80},  # RSI 범위 20-80
        "max_positions": 5,          # 동시 포지션 최대 5개
        "risk_level": 0.8,
        "color": "red"
    }
}

# 모니터링 대상 코인 (고정된 5개 코인)
TARGET_COINS = {
    "TIER_1": ["KRW-BTC", "KRW-ETH"],                    # 필수 코인
    "TIER_2": ["KRW-XRP", "KRW-SOL", "KRW-ADA"],        # 선택 코인
    "ALL": ["KRW-BTC", "KRW-ETH", "KRW-XRP", "KRW-SOL", "KRW-ADA"]
}

# 코인별 선별 기준 (PRD 요구사항)
COIN_SELECTION_CRITERIA = {
    "MIN_24H_VOLUME_KRW": 10000000000,  # 24시간 거래량 100억원 이상
    "MAX_SPREAD_PERCENT": 0.1,          # 호가 스프레드 0.1% 이하
    "VOLATILITY_RANGE": {"min": 2, "max": 8}  # 일일 변동성 2-8% 범위
}

# 기술적 분석 지표 설정
TECHNICAL_INDICATORS = {
    "RSI": {
        "period": 14,
        "overbought": 70,
        "oversold": 30
    },
    "MACD": {
        "fast_period": 12,
        "slow_period": 26,
        "signal_period": 9
    },
    "BOLLINGER_BANDS": {
        "period": 20,
        "std_dev": 2
    },
    "MOVING_AVERAGES": {
        "short": 5,
        "medium": 20,
        "long": 50
    }
}

# 비상 정지 조건 (PRD 요구사항)
EMERGENCY_STOP_CONDITIONS = {
    "DAILY_LOSS_LIMIT_PERCENT": 10,     # 일일 손실 한도 10%
    "CONSECUTIVE_LOSSES": 5,            # 연속 5회 손실
    "API_FAILURE_COUNT": 3,             # API 연결 실패 3회
    "MEMORY_USAGE_PERCENT": 80,         # 메모리 사용률 80% 초과
    "CPU_USAGE_PERCENT": 90             # CPU 사용률 90% 초과
}

# 성능 요구사항 (PRD 요구사항)
PERFORMANCE_REQUIREMENTS = {
    "MAX_ORDER_LATENCY_MS": 1000,       # 주문 실행 최대 지연시간 1초
    "MAX_SIGNAL_PROCESSING_MS": 500,    # 신호 처리 최대 시간 500ms
    "WEBSOCKET_RECONNECT_ATTEMPTS": 3,   # WebSocket 재연결 시도 횟수
    "MAX_MEMORY_USAGE_MB": 512,         # 최대 메모리 사용량 512MB
    "TARGET_CPU_USAGE_PERCENT": 30      # 목표 CPU 사용률 30%
}

# 알림 설정
NOTIFICATION_SETTINGS = {
    "TRADE_EXECUTION": True,            # 거래 체결 알림
    "LOSS_LIMIT_WARNING": True,         # 손실 한도 근접 경고
    "SYSTEM_ERROR": True,               # 시스템 오류 알림
    "DAILY_SUMMARY": True,              # 일일 결과 요약
    "EMERGENCY_STOP": True              # 비상 정지 알림
}

# WebSocket 실시간 데이터 설정
WEBSOCKET_CONFIG = {
    "RECONNECT_DELAY_SECONDS": 5,
    "PING_INTERVAL_SECONDS": 30,
    "MAX_RECONNECT_ATTEMPTS": 10,
    "HEARTBEAT_TIMEOUT_SECONDS": 60
}

# 데이터 저장 설정
DATA_STORAGE = {
    "TRADE_HISTORY_DAYS": 90,           # 거래 기록 보관 90일
    "PRICE_HISTORY_DAYS": 30,           # 가격 데이터 보관 30일
    "LOG_RETENTION_DAYS": 7,            # 로그 보관 7일
    "BACKUP_FREQUENCY_HOURS": 24        # 백업 주기 24시간
}


def get_position_size(total_balance: float, coin_symbol: str) -> int:
    """
    자금 규모에 따른 동적 포지션 크기 계산

    Args:
        total_balance: 총 잔고 (KRW)
        coin_symbol: 코인 심볼 (예: KRW-BTC)

    Returns:
        int: 해당 코인에 투자할 금액 (KRW)
    """
    # 비상 자금 제외
    available_balance = total_balance * (1 - SCALABLE_CAPITAL_MANAGER["EMERGENCY_RESERVE_RATIO"])

    # 코인별 가중치 적용
    coin_weight = SCALABLE_CAPITAL_MANAGER["COIN_ALLOCATION"].get(coin_symbol, 0)
    position_size = int(available_balance * coin_weight)

    # 최소 주문 금액 보장
    return max(position_size, SCALABLE_CAPITAL_MANAGER["MIN_ORDER_AMOUNT"])


def get_scaling_tier(total_balance: float) -> str:
    """자금 규모에 따른 티어 결정"""
    for tier, limits in SCALABLE_CAPITAL_MANAGER["SCALING_TIERS"].items():
        if limits["min"] <= total_balance <= limits["max"]:
            return tier
    return "ENTERPRISE" if total_balance > 500000000 else "SMALL"


# 설정 인스턴스 생성
settings = Settings()