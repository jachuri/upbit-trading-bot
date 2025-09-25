#!/usr/bin/env python3
"""
업비트 자동거래 봇 실행 스크립트
"""
import asyncio
import signal
import sys
from pathlib import Path

# 프로젝트 루트를 Python 경로에 추가
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.utils.logger import setup_logger
from loguru import logger


async def main():
    """메인 실행 함수"""
    setup_logger()
    logger.info("업비트 자동거래 봇 시작")

    try:
        # 환경 변수 확인
        from src.core.config import settings
        logger.info(f"설정 로드 완료 - Debug: {settings.DEBUG}, Sandbox: {settings.UPBIT_SANDBOX}")

        # FastAPI 서버 실행
        import uvicorn
        config = uvicorn.Config(
            "src.main:app",
            host=settings.HOST,
            port=settings.PORT,
            reload=settings.DEBUG,
            workers=settings.WORKERS,
            log_level=settings.LOG_LEVEL.lower(),
            access_log=True
        )

        server = uvicorn.Server(config)

        # 신호 핸들러 설정
        def signal_handler(sig, frame):
            logger.info(f"신호 {sig} 수신, 서버 종료 중...")
            server.should_exit = True

        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)

        # 서버 실행
        await server.serve()

    except KeyboardInterrupt:
        logger.info("사용자에 의해 중단됨")
    except Exception as e:
        logger.error(f"실행 중 오류 발생: {e}")
        raise
    finally:
        logger.info("업비트 자동거래 봇 종료")


if __name__ == "__main__":
    # Windows에서 ProactorEventLoop 사용
    if sys.platform.startswith('win'):
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n프로그램이 종료되었습니다.")
    except Exception as e:
        print(f"실행 오류: {e}")
        sys.exit(1)