"""
업비트 자동거래 봇 메인 애플리케이션
"""
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger

from .core.config import settings
from .utils.logger import setup_logger
from .api.trading import router as trading_router
from .websocket.endpoints import websocket_endpoint
from .websocket.manager import websocket_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    """애플리케이션 라이프사이클 관리"""
    # 시작시 초기화
    logger.info("업비트 자동거래 봇 시작")

    # WebSocket 하트비트 시작
    heartbeat_task = asyncio.create_task(websocket_manager.start_heartbeat())

    yield

    # 종료시 정리
    logger.info("업비트 자동거래 봇 종료")
    heartbeat_task.cancel()


def create_app() -> FastAPI:
    """FastAPI 애플리케이션 생성"""
    # 로거 설정
    setup_logger()

    # FastAPI 앱 생성
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description=settings.DESCRIPTION,
        debug=settings.DEBUG,
        lifespan=lifespan
    )

    # CORS 미들웨어 추가
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # 프로덕션에서는 구체적인 도메인 지정
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # API 라우터 등록
    app.include_router(trading_router, prefix=settings.API_V1_STR)

    # WebSocket 엔드포인트 등록
    @app.websocket("/ws")
    async def websocket_route(websocket: WebSocket):
        await websocket_endpoint(websocket)

    # 헬스 체크 엔드포인트
    @app.get("/health")
    async def health_check():
        """헬스 체크"""
        return {
            "status": "healthy",
            "version": settings.VERSION,
            "debug": settings.DEBUG,
            "sandbox": settings.UPBIT_SANDBOX
        }

    # 루트 엔드포인트
    @app.get("/")
    async def root():
        """루트 엔드포인트"""
        return {
            "message": "업비트 자동거래 봇 API",
            "version": settings.VERSION,
            "docs": "/docs",
            "websocket": "/ws"
        }

    logger.info(f"FastAPI 애플리케이션 생성 완료 (Debug: {settings.DEBUG})")
    return app


# FastAPI 앱 인스턴스
app = create_app()


if __name__ == "__main__":
    import uvicorn

    logger.info("개발 서버 시작")
    uvicorn.run(
        "main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        workers=1,  # 개발시에는 1개 워커만 사용
        log_level=settings.LOG_LEVEL.lower(),
        access_log=True
    )