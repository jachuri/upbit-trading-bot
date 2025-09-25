"""
애플리케이션 설정
"""
import os
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    """애플리케이션 설정"""

    # API 설정
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Upbit Trading Bot"
    VERSION: str = "1.0.0"
    DESCRIPTION: str = "고성능 업비트 자동거래 봇"

    # 서버 설정
    HOST: str = "0.0.0.0"
    PORT: int = 8000
    DEBUG: bool = False
    WORKERS: int = 1

    # 업비트 API 설정
    UPBIT_ACCESS_KEY: str = ""
    UPBIT_SECRET_KEY: str = ""
    UPBIT_SANDBOX: bool = True

    # 거래 설정
    TARGET_SYMBOLS: List[str] = ["BTC/KRW", "ETH/KRW", "XRP/KRW", "SOL/KRW", "ADA/KRW"]
    INITIAL_BALANCE: float = 50000.0  # 초기 자금 (KRW)
    MAX_BALANCE: float = 500000000.0  # 최대 목표 금액 (5억원)

    # 리스크 관리 설정
    RISK_LEVELS: dict = {
        "low": {
            "max_position_size_pct": 10.0,
            "max_daily_loss_pct": 2.0,
            "stop_loss_pct": 1.0,
            "take_profit_pct": 2.0,
            "max_open_positions": 2
        },
        "medium": {
            "max_position_size_pct": 20.0,
            "max_daily_loss_pct": 5.0,
            "stop_loss_pct": 2.0,
            "take_profit_pct": 4.0,
            "max_open_positions": 3
        },
        "high": {
            "max_position_size_pct": 40.0,
            "max_daily_loss_pct": 10.0,
            "stop_loss_pct": 3.0,
            "take_profit_pct": 6.0,
            "max_open_positions": 5
        }
    }

    # 기술적 분석 설정
    RSI_PERIOD: int = 14
    RSI_OVERSOLD: float = 30.0
    RSI_OVERBOUGHT: float = 70.0

    MACD_FAST: int = 12
    MACD_SLOW: int = 26
    MACD_SIGNAL: int = 9

    BB_PERIOD: int = 20
    BB_STD: float = 2.0

    SMA_SHORT: int = 20
    SMA_LONG: int = 50

    # WebSocket 설정
    WS_HEARTBEAT_INTERVAL: int = 30
    WS_MAX_CONNECTIONS: int = 100
    WS_TIMEOUT: int = 60

    # Redis 설정 (캐싱 및 세션 관리)
    REDIS_URL: str = "redis://localhost:6379"
    REDIS_DB: int = 0

    # 데이터베이스 설정
    DATABASE_URL: str = "postgresql+asyncpg://user:password@localhost/upbit_bot"

    # 로깅 설정
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "{time:YYYY-MM-DD HH:mm:ss} | {level} | {name} | {message}"
    LOG_FILE: str = "logs/trading_bot.log"
    LOG_ROTATION: str = "1 day"
    LOG_RETENTION: str = "30 days"

    # 성능 설정
    ORDER_EXECUTION_TIMEOUT: float = 1.0  # 1초 이내 주문 실행 목표
    MARKET_DATA_UPDATE_INTERVAL: float = 0.1  # 0.1초마다 시장 데이터 업데이트
    INDICATOR_CALCULATION_INTERVAL: float = 1.0  # 1초마다 지표 계산

    # 보안 설정
    SECRET_KEY: str = "your-secret-key-here"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    class Config:
        env_file = ".env"
        case_sensitive = True


# 싱글톤 설정 인스턴스
settings = Settings()


def get_risk_config(risk_level: str) -> dict:
    """리스크 레벨에 따른 설정 반환"""
    return settings.RISK_LEVELS.get(risk_level, settings.RISK_LEVELS["low"])


def get_trading_symbols() -> List[str]:
    """거래 대상 심볼 목록 반환"""
    return settings.TARGET_SYMBOLS


def is_production() -> bool:
    """프로덕션 환경 여부 확인"""
    return not settings.DEBUG and not settings.UPBIT_SANDBOX