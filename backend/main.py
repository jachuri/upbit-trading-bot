"""
업비트 초단타 자동투자봇 메인 실행 파일
FastAPI 기반 백엔드 서버
"""

from fastapi import FastAPI, WebSocket, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import asyncio
import logging
from pathlib import Path
import sys
import os
import json
from datetime import datetime

# 프로젝트 루트 경로 추가
sys.path.append(str(Path(__file__).parent.parent))

from config.settings import settings, SCALABLE_CAPITAL_MANAGER, RISK_STRATEGIES
from backend.core.trading_engine import TradingEngine
from backend.core.websocket_manager import WebSocketManager
from backend.api.routes import trading_router, monitor_router
from backend.utils.logger import setup_logger
from backend.websocket.real_time_manager import real_time_manager

# 로거 설정
logger = setup_logger()

# 글로벌 변수
trading_engine: TradingEngine = None
websocket_manager: WebSocketManager = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """애플리케이션 생명주기 관리 (startup & shutdown)"""
    global trading_engine, websocket_manager

    # Startup 로직
    logger.info("🚀 업비트 초단타 자동투자봇 시작")
    logger.info(f"📊 모드: {settings.TRADING_MODE}")
    logger.info(f"💰 최소 주문 금액: {settings.MIN_ORDER_AMOUNT:,}원")

    # 필요한 디렉토리 생성
    os.makedirs("data", exist_ok=True)
    os.makedirs("logs", exist_ok=True)

    try:
        # 거래 엔진 초기화
        trading_engine = TradingEngine()
        await trading_engine.initialize()

        # WebSocket 매니저 초기화
        websocket_manager = WebSocketManager()
        await websocket_manager.initialize()

        # 새로운 실시간 WebSocket 매니저 라우트 등록
        real_time_manager.register_routes(app)

        # 전역 상태를 앱 상태에 저장
        app.state.trading_engine = trading_engine
        app.state.websocket_manager = websocket_manager
        app.state.real_time_manager = real_time_manager

        logger.info("✅ 시스템 초기화 완료")

        # 확장성 테스트 로그
        test_balances = [50000, 500000, 5000000, 50000000, 500000000]
        logger.info("💡 확장성 시뮬레이션:")
        for balance in test_balances:
            btc_position = get_position_size(balance, "KRW-BTC")
            logger.info(f"  - {balance:,}원 → BTC 포지션: {btc_position:,}원")

    except Exception as e:
        logger.error(f"❌ 시스템 초기화 실패: {str(e)}")
        raise

    yield  # 애플리케이션이 실행되는 동안

    # Shutdown 로직
    logger.info("🔄 시스템 종료 중...")

    if trading_engine:
        await trading_engine.stop()
        logger.info("✅ 거래 엔진 정지 완료")

    if websocket_manager:
        await websocket_manager.close()
        logger.info("✅ WebSocket 연결 종료 완료")

    logger.info("👋 업비트 초단타 자동투자봇 종료")

# FastAPI 앱 인스턴스 (lifespan 적용)
app = FastAPI(
    title="업비트 초단타 자동투자봇",
    description="확장 가능한 스캘핑 트레이딩 시스템 (5만원 → 5억원)",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    lifespan=lifespan
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # 개발환경에서는 모든 도메인 허용
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# API 라우터 등록
app.include_router(trading_router, prefix="/api/v1/trading", tags=["Trading"])
app.include_router(monitor_router, prefix="/api/v1/monitor", tags=["Monitor"])

# 실시간 WebSocket 시스템 상태 확인 엔드포인트 (다른 위치로 이동 예정)


@app.get("/")
async def root():
    """루트 엔드포인트"""
    return {
        "message": "업비트 초단타 자동투자봇 API",
        "version": "1.0.0",
        "status": "running",
        "trading_mode": settings.TRADING_MODE,
        "supported_coins": list(SCALABLE_CAPITAL_MANAGER["COIN_ALLOCATION"].keys()),
        "risk_strategies": list(RISK_STRATEGIES.keys())
    }


@app.get("/api/v1/health")
async def health_check():
    """헬스 체크 엔드포인트"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "server": "running",
        "version": "1.0.0",
        "mode": settings.TRADING_MODE
    }


@app.get("/api/v1/websocket/status")
async def websocket_status():
    """실시간 WebSocket 시스템 상태 조회"""
    try:
        connection_stats = real_time_manager.get_connection_stats()
        return {
            "status": "active",
            "timestamp": datetime.now().isoformat(),
            "connections": connection_stats,
            "topics": real_time_manager.TOPICS
        }
    except Exception as e:
        logger.error(f"❌ WebSocket 상태 조회 오류: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


@app.websocket("/ws/legacy")
async def websocket_legacy_endpoint(websocket: WebSocket):
    """레거시 WebSocket 엔드포인트 (하위 호환성)"""
    global websocket_manager

    await websocket.accept()
    logger.info("🔗 레거시 WebSocket 클라이언트 연결 요청")

    if websocket_manager:
        await websocket_manager.add_client(websocket)
        logger.info("✅ 레거시 WebSocket 클라이언트 연결 완료")

        try:
            while True:
                # 클라이언트로부터 메시지 수신 대기
                data = await websocket.receive_text()
                logger.debug(f"📨 레거시 클라이언트 메시지: {data}")

                try:
                    # 메시지 파싱 및 처리
                    message = json.loads(data)
                    await handle_client_message(websocket, message, websocket_manager)
                except json.JSONDecodeError:
                    logger.error(f"❌ JSON 파싱 오류: {data}")
                except Exception as e:
                    logger.error(f"❌ 메시지 처리 오류: {str(e)}")

        except Exception as e:
            logger.error(f"❌ WebSocket 오류: {str(e)}")
        finally:
            await websocket_manager.remove_client(websocket)
            logger.info("🔌 레거시 WebSocket 클라이언트 연결 해제")
    else:
        await websocket.close()
        logger.error("❌ WebSocket 매니저가 초기화되지 않음")


async def handle_client_message(websocket: WebSocket, message: dict, ws_manager: WebSocketManager):
    """클라이언트 메시지 처리"""
    message_type = message.get('type', '')

    try:
        if message_type == 'ping':
            # Ping 응답
            response = {
                'type': 'pong',
                'timestamp': message.get('timestamp', ''),
                'server_time': datetime.now().isoformat()
            }
            await websocket.send_text(json.dumps(response))
            logger.debug("📡 Ping-Pong 응답 전송")

        elif message_type == 'request_coin_data':
            # 코인 데이터 요청 처리
            symbols = message.get('symbols', [])
            live_data = ws_manager.get_live_data()

            if live_data:
                response = {
                    'type': 'coin_data_response',
                    'data': live_data,
                    'symbols': symbols,
                    'timestamp': datetime.now().isoformat()
                }
                await websocket.send_text(json.dumps(response))
                logger.debug(f"📊 코인 데이터 응답 전송: {symbols}")

        elif message_type == 'request_portfolio':
            # 포트폴리오 데이터 요청 처리
            portfolio_data = {
                'totalAssets': 1000000,  # 임시 데이터
                'totalProfitLoss': 50000,
                'profitRate': 5.0,
                'investedAmount': 950000,
                'availableBalance': 50000,
                'coinHoldings': []
            }

            response = {
                'type': 'portfolio_update',
                'data': portfolio_data,
                'timestamp': datetime.now().isoformat()
            }
            await websocket.send_text(json.dumps(response))
            logger.debug("📈 포트폴리오 데이터 응답 전송")

        elif message_type == 'request_bot_status':
            # 봇 상태 요청 처리
            bot_status = {
                'isRunning': True,
                'currentStrategy': 'moderate',
                'totalTrades': 0,
                'successRate': 0.0,
                'lastTradeTime': datetime.now().isoformat(),
                'errorCount': 0
            }

            response = {
                'type': 'bot_status',
                'data': bot_status,
                'timestamp': datetime.now().isoformat()
            }
            await websocket.send_text(json.dumps(response))
            logger.debug("🤖 봇 상태 응답 전송")

        elif message_type == 'request_recent_trades':
            # 최근 거래 요청 처리
            limit = message.get('limit', 10)
            trades = []  # 임시로 빈 배열

            response = {
                'type': 'trade_log_response',
                'data': trades,
                'limit': limit,
                'timestamp': datetime.now().isoformat()
            }
            await websocket.send_text(json.dumps(response))
            logger.debug(f"📜 거래 로그 응답 전송: {limit}개")

        elif message_type == 'control_command':
            # 제어 명령 처리
            command_data = message.get('data', {})
            action = command_data.get('action', '')

            logger.info(f"🎮 제어 명령 수신: {action}")

            response = {
                'type': 'command_response',
                'data': {
                    'action': action,
                    'status': 'success',
                    'message': f'{action} 명령이 처리되었습니다.'
                },
                'timestamp': datetime.now().isoformat()
            }
            await websocket.send_text(json.dumps(response))

        else:
            logger.warning(f"⚠️ 알 수 없는 메시지 타입: {message_type}")

    except Exception as e:
        logger.error(f"❌ 메시지 처리 중 오류: {str(e)}")
        error_response = {
            'type': 'error',
            'message': str(e),
            'timestamp': datetime.now().isoformat()
        }
        await websocket.send_text(json.dumps(error_response))


# 유틸리티 함수들을 import
def get_position_size(total_balance: float, coin_symbol: str) -> int:
    """
    자금 규모에 따른 동적 포지션 크기 계산

    Args:
        total_balance: 총 잔고 (KRW)
        coin_symbol: 코인 심볼 (예: KRW-BTC)

    Returns:
        int: 해당 코인에 투자할 금액 (KRW)
    """
    from config.settings import get_position_size as calc_position_size
    return calc_position_size(total_balance, coin_symbol)


if __name__ == "__main__":
    import uvicorn

    # 개발 서버 실행
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.APP_PORT,
        reload=settings.APP_DEBUG,
        log_level=settings.LOG_LEVEL.lower()
    )