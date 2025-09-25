"""
로깅 유틸리티
업비트 초단타 자동투자봇 전용 로거 설정
Windows 환경 UTF-8 인코딩 최적화
"""

import logging
import os
import sys
from pathlib import Path
from datetime import datetime
from loguru import logger as loguru_logger
import io


# Windows 환경에서 UTF-8 인코딩 강제 설정
if sys.platform.startswith('win'):
    # 환경 변수로 UTF-8 강제 설정
    os.environ['PYTHONIOENCODING'] = 'utf-8'

    # stdout/stderr를 UTF-8로 재설정
    if hasattr(sys.stdout, 'reconfigure'):
        try:
            sys.stdout.reconfigure(encoding='utf-8', errors='replace')
            sys.stderr.reconfigure(encoding='utf-8', errors='replace')
        except:
            # reconfigure가 실패할 경우 TextIOWrapper로 래핑
            sys.stdout = io.TextIOWrapper(
                sys.stdout.buffer,
                encoding='utf-8',
                errors='replace',
                line_buffering=True
            )
            sys.stderr = io.TextIOWrapper(
                sys.stderr.buffer,
                encoding='utf-8',
                errors='replace',
                line_buffering=True
            )


def setup_logger(log_level: str = "INFO") -> logging.Logger:
    """
    Windows 환경에서 UTF-8 지원 커스텀 로거 설정

    Args:
        log_level: 로그 레벨 (DEBUG, INFO, WARNING, ERROR, CRITICAL)

    Returns:
        logging.Logger: 설정된 로거 인스턴스
    """
    # 로그 디렉토리 생성
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)

    # 오늘 날짜로 로그 파일명 생성
    today = datetime.now().strftime("%Y%m%d")
    log_file = log_dir / f"trading_bot_{today}.log"
    error_log_file = log_dir / f"trading_bot_error_{today}.log"

    # 기존 loguru 핸들러 제거
    loguru_logger.remove()

    # Windows 환경에서 안전한 콘솔 출력 설정
    console_format = (
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green> | "
        "<level>{level: <8}</level> | "
        "<cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - "
        "<level>{message}</level>"
    )

    try:
        # 먼저 colorize=True로 시도
        loguru_logger.add(
            sys.stdout,
            format=console_format,
            level=log_level,
            colorize=True,
            catch=True
        )
    except Exception:
        # colorize 실패시 False로 폴백
        simple_format = (
            "{time:YYYY-MM-DD HH:mm:ss} | "
            "{level: <8} | "
            "{name}:{function}:{line} - {message}"
        )
        loguru_logger.add(
            sys.stdout,
            format=simple_format,
            level=log_level,
            colorize=False,
            catch=True
        )

    # 일반 로그 파일 설정 (파일은 항상 UTF-8로 저장)
    loguru_logger.add(
        str(log_file),
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level=log_level,
        rotation="1 day",
        retention="7 days",
        compression="zip",
        catch=True
    )

    # 에러 로그 파일 설정 (ERROR 이상만)
    loguru_logger.add(
        str(error_log_file),
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}\n{exception}",
        level="ERROR",
        rotation="1 day",
        retention="30 days",
        compression="zip",
        catch=True
    )

    # 거래 전용 로그 파일 설정
    trade_log_file = log_dir / f"trades_{today}.log"
    loguru_logger.add(
        str(trade_log_file),
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {message}",
        level="INFO",
        rotation="1 day",
        retention="90 days",  # 거래 기록은 90일 보관
        compression="zip",
        catch=True,
        filter=lambda record: "TRADE" in record.get("extra", {}).get("type", "")
    )

    # 표준 logging을 loguru로 리다이렉트
    class InterceptHandler(logging.Handler):
        def emit(self, record):
            # Get corresponding Loguru level if it exists
            try:
                level = loguru_logger.level(record.levelname).name
            except ValueError:
                level = record.levelno

            # Find caller from where originated the logged message
            frame, depth = logging.currentframe(), 2
            while frame and frame.f_code.co_filename == logging.__file__:
                frame = frame.f_back
                depth += 1

            loguru_logger.opt(depth=depth, exception=record.exc_info).log(level, record.getMessage())

    # 표준 logging 설정
    logging.basicConfig(handlers=[InterceptHandler()], level=0, force=True)

    # 초기화 성공 로그 (이모지와 한글 테스트)
    loguru_logger.info("🚀 로거 초기화 완료 - UTF-8 인코딩 설정됨")

    return loguru_logger


def get_trade_logger():
    """거래 전용 로거 반환"""
    return loguru_logger.bind(type="TRADE")


def get_system_logger():
    """시스템 전용 로거 반환"""
    return loguru_logger.bind(type="SYSTEM")


def get_api_logger():
    """API 전용 로거 반환"""
    return loguru_logger.bind(type="API")


def safe_log_message(message: str) -> str:
    """
    Windows 환경에서 안전한 로그 메시지 처리

    Args:
        message: 원본 메시지

    Returns:
        str: 안전하게 처리된 메시지
    """
    try:
        # 이모지와 특수문자를 안전하게 처리
        return message.encode('utf-8', errors='replace').decode('utf-8')
    except Exception:
        # 최악의 경우 ASCII로 폴백
        return message.encode('ascii', errors='ignore').decode('ascii')


def log_trade_execution(
    coin: str,
    side: str,  # buy or sell
    amount: float,
    price: float,
    order_type: str = "market"
):
    """
    거래 실행 로그 전용 함수

    Args:
        coin: 코인 심볼 (예: KRW-BTC)
        side: 거래 방향 (buy/sell)
        amount: 거래 수량
        price: 거래 가격
        order_type: 주문 유형 (market/limit)
    """
    trade_logger = get_trade_logger()
    message = (
        f"💰 TRADE_EXECUTION | {coin} | {side.upper()} | "
        f"Amount: {amount:.8f} | Price: {price:,.0f} | "
        f"Type: {order_type.upper()} | Value: {amount * price:,.0f}원"
    )
    trade_logger.info(safe_log_message(message))


def log_strategy_signal(
    coin: str,
    signal: str,  # BUY, SELL, HOLD
    strategy: str,
    indicators: dict,
    confidence: float = 0.0
):
    """
    전략 신호 로그 전용 함수

    Args:
        coin: 코인 심볼
        signal: 신호 (BUY/SELL/HOLD)
        strategy: 전략명 (LOW_RISK/MEDIUM_RISK/HIGH_RISK)
        indicators: 기술적 지표 값들
        confidence: 신뢰도 (0.0 ~ 1.0)
    """
    trade_logger = get_trade_logger()
    indicators_str = " | ".join([f"{k}: {v}" for k, v in indicators.items()])
    message = (
        f"📊 STRATEGY_SIGNAL | {coin} | {signal} | "
        f"Strategy: {strategy} | Confidence: {confidence:.2%} | "
        f"Indicators: {indicators_str}"
    )
    trade_logger.info(safe_log_message(message))


def log_risk_management(
    coin: str,
    action: str,  # STOP_LOSS, TAKE_PROFIT, POSITION_LIMIT
    current_price: float,
    trigger_price: float,
    pnl_percent: float
):
    """
    리스크 관리 로그 전용 함수

    Args:
        coin: 코인 심볼
        action: 리스크 관리 액션
        current_price: 현재 가격
        trigger_price: 트리거 가격
        pnl_percent: 수익률 (%)
    """
    trade_logger = get_trade_logger()
    message = (
        f"⚠️  RISK_MANAGEMENT | {coin} | {action} | "
        f"Current: {current_price:,.0f} | Trigger: {trigger_price:,.0f} | "
        f"PnL: {pnl_percent:+.2%}"
    )
    trade_logger.warning(safe_log_message(message))


def log_system_performance(
    cpu_percent: float,
    memory_mb: float,
    latency_ms: float,
    active_positions: int
):
    """
    시스템 성능 로그 전용 함수

    Args:
        cpu_percent: CPU 사용률 (%)
        memory_mb: 메모리 사용량 (MB)
        latency_ms: 평균 지연시간 (ms)
        active_positions: 활성 포지션 수
    """
    system_logger = get_system_logger()
    message = (
        f"⚡ SYSTEM_PERFORMANCE | "
        f"CPU: {cpu_percent:.1f}% | Memory: {memory_mb:.1f}MB | "
        f"Latency: {latency_ms:.0f}ms | Positions: {active_positions}"
    )
    system_logger.info(safe_log_message(message))


def log_api_call(
    endpoint: str,
    method: str,
    status_code: int,
    response_time_ms: float,
    error: str = None
):
    """
    API 호출 로그 전용 함수

    Args:
        endpoint: API 엔드포인트
        method: HTTP 메소드
        status_code: 응답 상태 코드
        response_time_ms: 응답 시간 (ms)
        error: 에러 메시지 (있을 경우)
    """
    api_logger = get_api_logger()

    if error:
        message = (
            f"❌ API_ERROR | {method} {endpoint} | "
            f"Status: {status_code} | Time: {response_time_ms:.0f}ms | "
            f"Error: {error}"
        )
        api_logger.error(safe_log_message(message))
    else:
        message = (
            f"✅ API_SUCCESS | {method} {endpoint} | "
            f"Status: {status_code} | Time: {response_time_ms:.0f}ms"
        )
        api_logger.info(safe_log_message(message))


# 모듈 로드시 자동으로 UTF-8 인코딩 테스트
if __name__ == "__main__":
    # 테스트 실행
    test_logger = setup_logger("DEBUG")
    test_logger.info("🎯 UTF-8 인코딩 테스트: 한글과 이모지가 정상적으로 출력됩니다!")
    test_logger.debug("🔍 디버그 메시지: 특수문자 ₩, €, ¥, £ 테스트")
    test_logger.warning("⚠️  경고 메시지: 한글 인코딩 검증 완료")
    test_logger.error("❌ 에러 메시지: 유니코드 문자 처리 확인")

    # 거래 로그 테스트
    log_trade_execution("KRW-BTC", "buy", 0.001, 50000000)
    log_strategy_signal("KRW-ETH", "BUY", "HIGH_RISK", {"RSI": 25.5, "MACD": 0.02}, 0.85)
    log_risk_management("KRW-XRP", "STOP_LOSS", 1000, 950, -5.0)
    log_system_performance(25.3, 512.7, 45, 3)
    log_api_call("/api/v1/orders", "POST", 200, 123.4)