"""
업비트 초단타 자동투자봇 메인 실행 파일
FastAPI 기반 백엔드 서버 - lifespan 패턴 적용
"""

from fastapi import FastAPI, WebSocket, HTTPException, Request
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
# from backend.api.routes import trading_router, monitor_router
from backend.utils.logger import setup_logger

# 로거 설정
logger = setup_logger()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """애플리케이션 수명 주기 관리 - 간단한 버전"""
    # 시작 시 초기화
    print("FastAPI lifespan startup")
    logger.info("🚀 업비트 초단타 자동투자봇 시작")

    yield

    # 종료 시 정리
    print("FastAPI lifespan shutdown")
    logger.info("👋 업비트 초단타 자동투자봇 종료")


# FastAPI 앱 인스턴스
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

# API 라우터 등록 - 임시 주석 처리
# app.include_router(trading_router, prefix="/api/v1/trading", tags=["Trading"])
# app.include_router(monitor_router, prefix="/api/v1/monitor", tags=["Monitor"])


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
    """헬스 체크 엔드포인트 - 간단한 버전"""
    return {
        "status": "healthy",
        "message": "Health check working"
    }


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """실시간 데이터 WebSocket 엔드포인트"""
    await websocket.accept()
    logger.info("🔗 새로운 WebSocket 클라이언트 연결 요청")

    if hasattr(app.state, 'websocket_manager') and app.state.websocket_manager:
        await app.state.websocket_manager.add_client(websocket)
        logger.info("✅ WebSocket 클라이언트 연결 완료")

        try:
            while True:
                # 클라이언트로부터 메시지 수신 대기
                data = await websocket.receive_text()
                logger.debug(f"📨 클라이언트 메시지: {data}")

                try:
                    # 메시지 파싱 및 처리
                    message = json.loads(data)
                    await handle_client_message(websocket, message, app.state.websocket_manager)
                except json.JSONDecodeError:
                    logger.error(f"❌ JSON 파싱 오류: {data}")
                except Exception as e:
                    logger.error(f"❌ 메시지 처리 오류: {str(e)}")

        except Exception as e:
            logger.error(f"❌ WebSocket 오류: {str(e)}")
        finally:
            await app.state.websocket_manager.remove_client(websocket)
            logger.info("🔌 WebSocket 클라이언트 연결 해제")
    else:
        await websocket.close()
        logger.error("❌ WebSocket 매니저가 초기화되지 않음")


async def handle_client_message(websocket: WebSocket, message: dict, ws_manager):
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


# 유틸리티 함수들을 import - 임시 주석 처리
# def get_position_size(total_balance: float, coin_symbol: str) -> int:
#     """
#     자금 규모에 따른 동적 포지션 크기 계산
#
#     Args:
#         total_balance: 총 잔고 (KRW)
#         coin_symbol: 코인 심볼 (예: KRW-BTC)
#
#     Returns:
#         int: 해당 코인에 투자할 금액 (KRW)
#     """
#     from config.settings import get_position_size as calc_position_size
#     return calc_position_size(total_balance, coin_symbol)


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