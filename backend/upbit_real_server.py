#!/usr/bin/env python3
"""
실제 업비트 API를 연결한 자동투자봇 서버
실시간 데이터 수신 및 거래 기능 포함
"""
import os
import sys
import json
import asyncio
import multiprocessing as mp
from datetime import datetime
from typing import Dict, Any, List, Optional
import logging
import threading
from queue import Queue

# FastAPI 및 WebSocket 관련
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn

# 업비트 API 관련
import pyupbit

# 환경변수 로드
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), '..', '.env'))

# 로깅 설정
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

# FastAPI 앱 생성
app = FastAPI(
    title="업비트 자동투자봇 API",
    description="실시간 초단타 트레이딩 시스템 (실제 API 연결)",
    version="2.0.0"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 전역 상태
bot_status = {
    "status": "stopped",  # stopped, running, paused
    "strategy": "MEDIUM",    # LOW, MEDIUM, HIGH
    "total_balance": 0,
    "active_trades": 0,
    "daily_pnl": 0,
    "started_at": None,
    "isRunning": False,
    "currentStrategy": "MEDIUM"
}

# 5개 코인 설정
COINS = ["KRW-BTC", "KRW-ETH", "KRW-XRP", "KRW-SOL", "KRW-ADA"]
coin_data = {
    coin: {
        "symbol": coin,
        "price": 0,
        "change": 0,
        "change_rate": 0,
        "volume": 0,
        "position": 0,
        "pnl": 0,
        "last_updated": None
    } for coin in COINS
}

# WebSocket 연결 관리
connected_clients: List[WebSocket] = []

# 실시간 데이터 큐
data_queue = Queue()
upbit = None

class UpbitDataReceiver:
    """업비트 실시간 데이터 수신 클래스"""

    def __init__(self):
        self.wm = None
        self.running = False
        self.thread = None

    def start(self):
        """실시간 데이터 수신 시작"""
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._run_websocket, daemon=True)
            self.thread.start()
            logger.info("업비트 실시간 데이터 수신 시작")

    def stop(self):
        """실시간 데이터 수신 중지"""
        self.running = False
        if self.wm:
            self.wm.terminate()
            self.wm = None
        logger.info("업비트 실시간 데이터 수신 중지")

    def _run_websocket(self):
        """WebSocket 데이터 수신 루프"""
        try:
            # pyupbit WebSocket 매니저 생성
            self.wm = pyupbit.WebSocketManager("ticker", COINS)
            logger.info(f"WebSocket 매니저 생성 완료 - {COINS}")

            while self.running:
                try:
                    # 실시간 데이터 수신
                    data = self.wm.get()
                    if data:
                        # 데이터 큐에 추가
                        data_queue.put(data)
                        logger.info(f"실시간 데이터 수신: {data.get('code', 'unknown')} - 가격: {data.get('trade_price', 0)}")
                    else:
                        # 데이터가 없으면 잠시 대기
                        import time
                        time.sleep(0.1)
                except Exception as e:
                    logger.error(f"데이터 수신 오류: {e}")
                    import time
                    time.sleep(1)  # 에러 시 1초 대기 후 재시도
                    continue

        except Exception as e:
            logger.error(f"WebSocket 연결 오류: {e}")
        finally:
            if self.wm:
                try:
                    self.wm.terminate()
                except:
                    pass

# 데이터 수신기 인스턴스
data_receiver = UpbitDataReceiver()

@app.on_event("startup")
async def startup_event():
    """서버 시작 시 초기화"""
    global upbit

    try:
        # 업비트 API 키 확인
        access_key = os.getenv("UPBIT_ACCESS_KEY")
        secret_key = os.getenv("UPBIT_SECRET_KEY")

        if access_key and secret_key:
            # 실거래용 업비트 객체 생성
            upbit = pyupbit.Upbit(access_key, secret_key)
            logger.info("업비트 실거래 API 연결됨")

            # 잔고 정보 업데이트
            try:
                balances = upbit.get_balances()
                if balances:
                    krw_balance = next((b for b in balances if b['currency'] == 'KRW'), None)
                    if krw_balance:
                        bot_status["total_balance"] = float(krw_balance['balance'])
                        logger.info(f"현재 KRW 잔고: {bot_status['total_balance']:,.0f}원")
            except Exception as e:
                logger.error(f"잔고 조회 실패: {e}")
                bot_status["total_balance"] = 0
        else:
            logger.warning("업비트 API 키가 설정되지 않음 - 조회 전용 모드")
            upbit = None
            bot_status["total_balance"] = 1000000  # 모의 잔고

        # 초기 코인 가격 정보 로드
        await update_initial_prices()

        # 실시간 데이터 수신 시작
        data_receiver.start()

        # 백그라운드 작업 시작
        asyncio.create_task(process_realtime_data())

        logger.info("업비트 자동투자봇 서버 시작됨")

    except Exception as e:
        logger.error(f"서버 시작 오류: {e}")

async def update_initial_prices():
    """초기 코인 가격 정보 로드"""
    try:
        # 현재 가격 정보 조회
        tickers = pyupbit.get_tickers("KRW")
        current_prices = pyupbit.get_current_price(COINS)

        for coin in COINS:
            if coin in current_prices:
                price = current_prices[coin]
                coin_data[coin].update({
                    "price": price,
                    "last_updated": datetime.now().isoformat()
                })

        logger.info("초기 코인 가격 정보 로드 완료")

    except Exception as e:
        logger.error(f"초기 가격 정보 로드 실패: {e}")

async def process_realtime_data():
    """실시간 데이터 처리 백그라운드 작업"""
    while True:
        try:
            if not data_queue.empty():
                data = data_queue.get_nowait()

                # 데이터 파싱 및 업데이트
                if isinstance(data, dict) and 'code' in data:
                    coin_code = data['code']
                    if coin_code in COINS:
                        # Context7에서 확인한 최신 업비트 API 구조에 맞춰 데이터 파싱
                        trade_price = float(data.get('trade_price', 0))
                        change_rate = float(data.get('signed_change_rate', 0)) * 100
                        acc_trade_volume = float(data.get('acc_trade_volume_24h', 0))
                        high_price = float(data.get('high_price', 0))
                        low_price = float(data.get('low_price', 0))

                        # 코인 데이터 업데이트
                        coin_data[coin_code].update({
                            "symbol": coin_code.replace('KRW-', ''),
                            "currentPrice": trade_price,
                            "price": trade_price,
                            "change": data.get('change', 'EVEN'),
                            "change_rate": change_rate,
                            "changeRate": change_rate,
                            "volume": acc_trade_volume,
                            "high24h": high_price,
                            "low24h": low_price,
                            "marketCap": trade_price * acc_trade_volume,  # 근사치
                            "last_updated": datetime.now().isoformat(),
                            "lastUpdated": datetime.now().isoformat()
                        })

                        # 클라이언트에게 실시간 데이터 전송 (프론트엔드 형식에 맞춤)
                        await broadcast_message({
                            "type": "coin_data",
                            "data": {
                                "symbol": coin_code.replace('KRW-', ''),
                                "currentPrice": trade_price,
                                "changeRate": change_rate,
                                "volume": acc_trade_volume,
                                "high24h": high_price,
                                "low24h": low_price,
                                "marketCap": trade_price * acc_trade_volume,
                                "lastUpdated": datetime.now().isoformat()
                            }
                        })

        except Exception as e:
            logger.error(f"실시간 데이터 처리 오류: {e}")

        await asyncio.sleep(0.1)  # 100ms마다 체크

async def run_trading_strategy():
    """봇 전략 실행 로직"""
    logger.info("트레이딩 전략 실행 시작")

    while bot_status["status"] == "running":
        try:
            strategy = bot_status["strategy"]

            # 전략별 매개변수 설정
            if strategy == "LOW":
                risk_factor = 0.01  # 1%
                profit_target = 0.5  # 0.5%
            elif strategy == "MEDIUM":
                risk_factor = 0.02  # 2%
                profit_target = 1.0  # 1%
            elif strategy == "HIGH":
                risk_factor = 0.05  # 5%
                profit_target = 2.0  # 2%

            # 코인별 전략 실행 (예시 로직)
            for coin_code in COINS:
                if bot_status["status"] != "running":
                    break

                coin_info = coin_data[coin_code]
                current_price = coin_info.get("price", 0)
                change_rate = coin_info.get("change_rate", 0)

                # 간단한 전략 로직 (실제로는 더 복잡한 알고리즘 필요)
                if abs(change_rate) > risk_factor * 100:  # 변화율이 위험 임계값을 초과하는 경우
                    logger.info(f"{coin_code} 전략 시그널 감지: 변화율 {change_rate:.2f}%, 위험도 {strategy}")

                    # 여기서 실제 거래 로직을 구현할 수 있음
                    # 현재는 로그만 출력

            # 봇 상태 업데이트
            if upbit:
                try:
                    balances = upbit.get_balances()
                    krw_balance = next((b for b in balances if b['currency'] == 'KRW'), None)
                    if krw_balance:
                        bot_status["total_balance"] = float(krw_balance['balance'])
                except Exception as e:
                    logger.error(f"잔고 업데이트 오류: {e}")

            await asyncio.sleep(1)  # 1초마다 전략 실행

        except Exception as e:
            logger.error(f"전략 실행 오류: {e}")
            await asyncio.sleep(5)  # 오류 시 5초 대기

    logger.info("트레이딩 전략 실행 중지")

@app.get("/")
async def root():
    """루트 엔드포인트"""
    return {
        "message": "업비트 자동투자봇 API 서버 (실제 연결)",
        "version": "2.0.0",
        "status": "running",
        "api_connected": upbit is not None
    }

@app.get("/health")
async def health_check():
    """헬스 체크 엔드포인트"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "uptime": "running",
        "api_status": "connected" if upbit else "disconnected",
        "realtime_data": data_receiver.running
    }

@app.get("/api/v1/bot/status")
async def get_bot_status():
    """봇 상태 조회"""
    return {
        "status": bot_status["status"],
        "strategy": bot_status["strategy"],
        "total_balance": bot_status["total_balance"],
        "active_trades": bot_status["active_trades"],
        "daily_pnl": bot_status["daily_pnl"],
        "started_at": bot_status["started_at"],
        "api_connected": upbit is not None
    }

@app.post("/api/v1/bot/start")
async def start_bot():
    """봇 시작"""
    if bot_status["status"] == "running":
        return {"message": "봇이 이미 실행 중입니다", "status": "running"}

    bot_status.update({
        "status": "running",
        "isRunning": True,
        "started_at": datetime.now().isoformat(),
        "active_trades": 0,
        "daily_pnl": 0
    })

    # 봇 전략 로직 시작 (백그라운드 작업)
    asyncio.create_task(run_trading_strategy())

    # 모든 클라이언트에게 상태 변경 알림
    await broadcast_message({
        "type": "bot_status",
        "data": bot_status
    })

    logger.info(f"봇 시작됨: {bot_status['strategy']} 전략")
    return {"message": "봇이 시작되었습니다", "strategy": bot_status["strategy"]}

@app.post("/api/v1/bot/stop")
async def stop_bot():
    """봇 중지"""
    bot_status.update({
        "status": "stopped",
        "isRunning": False,
        "started_at": None,
        "active_trades": 0
    })

    await broadcast_message({
        "type": "bot_status",
        "data": bot_status
    })

    logger.info("봇 중지됨")
    return {"message": "봇이 중지되었습니다"}

@app.post("/api/v1/bot/liquidate")
async def liquidate_all():
    """전체 청산"""
    try:
        if not upbit:
            return {"error": "API 키가 설정되지 않았습니다", "liquidated": []}

        liquidated_positions = []
        balances = upbit.get_balances()

        for balance in balances:
            if balance['currency'] != 'KRW' and float(balance['balance']) > 0:
                coin_code = f"KRW-{balance['currency']}"
                try:
                    # 시장가 매도 주문
                    result = upbit.sell_market_order(coin_code, float(balance['balance']))
                    if result:
                        liquidated_positions.append({
                            "coin": coin_code,
                            "amount": float(balance['balance']),
                            "order_id": result.get('uuid')
                        })

                        # 코인 데이터에서 포지션 제거
                        if coin_code in coin_data:
                            coin_data[coin_code]["position"] = 0
                            coin_data[coin_code]["pnl"] = 0

                except Exception as e:
                    logger.error(f"{coin_code} 청산 실패: {e}")

        # 활성 거래 수 초기화
        bot_status["active_trades"] = 0

        await broadcast_message({
            "type": "liquidation_complete",
            "data": {
                "liquidated_positions": liquidated_positions,
                "timestamp": datetime.now().isoformat()
            }
        })

        logger.info(f"전체 청산 완료: {len(liquidated_positions)}개 포지션")
        return {
            "message": "전체 청산이 완료되었습니다",
            "liquidated_positions": liquidated_positions
        }

    except Exception as e:
        logger.error(f"전체 청산 오류: {e}")
        raise HTTPException(status_code=500, detail=f"청산 중 오류 발생: {str(e)}")

@app.get("/api/v1/account/balance")
async def get_account_balance():
    """계정 잔고 조회"""
    try:
        if upbit:
            balances = upbit.get_balances()
            return {
                "balances": balances,
                "timestamp": datetime.now().isoformat()
            }
        else:
            # 모의 잔고
            return {
                "balances": [
                    {"currency": "KRW", "balance": str(bot_status["total_balance"]), "locked": "0", "avg_buy_price": "0"},
                    {"currency": "BTC", "balance": "0", "locked": "0", "avg_buy_price": "0"}
                ],
                "timestamp": datetime.now().isoformat()
            }
    except Exception as e:
        logger.error(f"잔고 조회 오류: {e}")
        raise HTTPException(status_code=500, detail=f"잔고 조회 중 오류 발생: {str(e)}")

@app.post("/api/v1/bot/strategy")
async def change_strategy(request: dict):
    """봇 전략 변경"""
    try:
        strategy = request.get("strategy")
        if strategy not in ["LOW", "MEDIUM", "HIGH"]:
            raise HTTPException(status_code=400, detail="올바르지 않은 전략입니다. LOW, MEDIUM, HIGH 중 선택하세요.")

        bot_status["strategy"] = strategy
        bot_status["currentStrategy"] = strategy

        # 모든 클라이언트에게 전략 변경 알림
        await broadcast_message({
            "type": "strategy_changed",
            "data": {
                "strategy": strategy,
                "timestamp": datetime.now().isoformat()
            }
        })

        logger.info(f"봇 전략 변경: {strategy}")
        return {"message": f"전략이 {strategy}로 변경되었습니다", "strategy": strategy}

    except Exception as e:
        logger.error(f"전략 변경 오류: {e}")
        raise HTTPException(status_code=500, detail=f"전략 변경 중 오류 발생: {str(e)}")

@app.get("/api/v1/coins")
async def get_coins():
    """코인 현황 조회"""
    return {
        "coins": coin_data,
        "timestamp": datetime.now().isoformat()
    }

@app.get("/api/v1/portfolio")
async def get_portfolio():
    """포트폴리오 현황"""
    total_position_value = 0

    # 실제 잔고 조회 (API 키가 있는 경우)
    if upbit:
        try:
            balances = upbit.get_balances()
            for balance in balances:
                if balance['currency'] != 'KRW':
                    coin_code = f"KRW-{balance['currency']}"
                    if coin_code in coin_data:
                        position_value = float(balance['balance']) * coin_data[coin_code]["price"]
                        total_position_value += position_value
                        coin_data[coin_code]["position"] = float(balance['balance'])
        except Exception as e:
            logger.error(f"포트폴리오 조회 오류: {e}")

    return {
        "total_balance": bot_status["total_balance"],
        "position_value": total_position_value,
        "cash_balance": bot_status["total_balance"] - total_position_value,
        "daily_pnl": bot_status["daily_pnl"],
        "pnl_percent": (bot_status["daily_pnl"] / bot_status["total_balance"]) * 100 if bot_status["total_balance"] > 0 else 0
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket 엔드포인트"""
    await websocket.accept()
    connected_clients.append(websocket)
    logger.info(f"클라이언트 연결됨 (총 {len(connected_clients)}개)")

    try:
        # 초기 데이터 전송
        await websocket.send_json({
            "type": "init",
            "data": {
                "bot_status": bot_status,
                "coins": coin_data,
                "portfolio": {
                    "total_balance": bot_status["total_balance"],
                    "daily_pnl": bot_status["daily_pnl"]
                },
                "api_connected": upbit is not None
            }
        })

        # 클라이언트로부터 메시지 대기
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)

            # 클라이언트 메시지 처리
            if message.get("type") == "ping":
                await websocket.send_json({"type": "pong"})
            elif message.get("type") == "request_data":
                # 최신 데이터 전송
                await websocket.send_json({
                    "type": "data_update",
                    "data": {
                        "coins": coin_data,
                        "bot_status": bot_status,
                        "timestamp": datetime.now().isoformat()
                    }
                })

    except WebSocketDisconnect:
        if websocket in connected_clients:
            connected_clients.remove(websocket)
        logger.info(f"클라이언트 연결 해제 (현재 {len(connected_clients)}개)")

async def broadcast_message(message: Dict[str, Any]):
    """모든 연결된 클라이언트에게 메시지 브로드캐스트"""
    if connected_clients:
        dead_clients = []
        for client in connected_clients:
            try:
                await client.send_json(message)
            except Exception as e:
                logger.debug(f"클라이언트 전송 오류: {e}")
                dead_clients.append(client)

        # 끊어진 연결 제거
        for dead_client in dead_clients:
            try:
                if dead_client in connected_clients:
                    connected_clients.remove(dead_client)
            except ValueError:
                pass  # 이미 제거된 경우 무시

@app.on_event("shutdown")
async def shutdown_event():
    """서버 종료 시 정리 작업"""
    data_receiver.stop()
    logger.info("서버 종료됨")

if __name__ == "__main__":
    port = int(os.getenv("APP_PORT", 8000))
    if port == 3000:  # 프론트엔드와 포트 충돌 방지
        port = 8000

    print(f"""
    Upbit Auto Trading Bot Server (REAL API) Starting

    Server: http://localhost:{port}
    API Docs: http://localhost:{port}/docs
    WebSocket: ws://localhost:{port}/ws

    REAL Upbit API Connected - Trade with Caution!
    """)

    uvicorn.run(
        "upbit_real_server:app",
        host="0.0.0.0",
        port=port,
        reload=False,  # 실거래에서는 reload 비활성화
        log_level="info"
    )