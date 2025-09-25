"""
로깅 유틸리티
Windows 환경 UTF-8 인코딩 최적화
"""
import sys
import os
import io
from loguru import logger
from pathlib import Path

from ..core.config import settings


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


def setup_logger():
    """Windows 환경에서 UTF-8 지원 로거 설정"""
    # 기존 로거 제거
    logger.remove()

    # 로그 디렉토리 생성
    log_dir = Path(settings.LOG_FILE).parent
    log_dir.mkdir(parents=True, exist_ok=True)

    # Windows 환경에서 안전한 콘솔 출력 설정
    console_format = settings.LOG_FORMAT.replace(
        "{time:YYYY-MM-DD HH:mm:ss}",
        "<green>{time:YYYY-MM-DD HH:mm:ss}</green>"
    ).replace(
        "{level}",
        "<level>{level}</level>"
    ).replace(
        "{name}",
        "<cyan>{name}</cyan>"
    ).replace(
        "{message}",
        "<level>{message}</level>"
    )

    try:
        # 먼저 colorize=True로 시도
        logger.add(
            sys.stdout,
            format=console_format,
            level=settings.LOG_LEVEL,
            colorize=True,
            backtrace=True,
            diagnose=True,
            catch=True
        )
    except Exception:
        # colorize 실패시 False로 폴백
        logger.add(
            sys.stdout,
            format=settings.LOG_FORMAT,
            level=settings.LOG_LEVEL,
            colorize=False,
            backtrace=True,
            diagnose=True,
            catch=True
        )

    # 일반 로그 파일 설정 (파일은 자동으로 UTF-8로 저장)
    logger.add(
        settings.LOG_FILE,
        format=settings.LOG_FORMAT,
        level=settings.LOG_LEVEL,
        rotation=settings.LOG_ROTATION,
        retention=settings.LOG_RETENTION,
        compression="zip",
        backtrace=True,
        diagnose=True,
        catch=True
    )

    # 에러 전용 로그 파일
    error_log_file = log_dir / "errors.log"
    logger.add(
        str(error_log_file),
        format=settings.LOG_FORMAT,
        level="ERROR",
        rotation=settings.LOG_ROTATION,
        retention=settings.LOG_RETENTION,
        compression="zip",
        backtrace=True,
        diagnose=True,
        catch=True
    )

    # 초기화 성공 로그 (이모지와 한글 테스트)
    logger.info(safe_log_message("🚀 로거 설정 완료 - UTF-8 인코딩 지원"))


def get_logger(name: str = None):
    """이름이 있는 로거 반환"""
    if name:
        return logger.bind(name=name)
    return logger


def test_logger_encoding():
    """로거 인코딩 테스트"""
    test_messages = [
        "🎯 UTF-8 인코딩 테스트: 한글과 이모지 출력",
        "💰 거래 로그: KRW-BTC 매수 완료",
        "📊 전략 신호: RSI 과매도 구간 진입",
        "⚠️  리스크 경고: 손절매 트리거 발동",
        "⚡ 시스템 성능: CPU 사용률 정상",
        "✅ API 호출 성공: 업비트 연결 확인",
        "❌ 에러 발생: 네트워크 연결 실패",
        "🔍 디버그: 특수문자 ₩, €, ¥, £ 처리 확인"
    ]

    for msg in test_messages:
        logger.info(safe_log_message(msg))


# 모듈 로드시 자동 테스트
if __name__ == "__main__":
    setup_logger()
    test_logger_encoding()
    logger.success(safe_log_message("✨ 로거 인코딩 테스트 완료!"))