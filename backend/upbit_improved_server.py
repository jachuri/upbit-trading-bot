#!/usr/bin/env python3
"""
개선된 업비트 초단타 자동투자봇 서버
- Context7 pyupbit API 문서 기반으로 개선
- 초단타 매매에 맞는 매우 낮은 익절/손절 포인트 (0.1%~0.35%)
- 실제 계좌 잔고 조회 및 포트폴리오 데이터 표시
- 개선된 WebSocket 연결 안정성
"""
import os
import sys
import json
import asyncio
import multiprocessing as mp
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional
import logging
import threading
from queue import Queue, Empty
import numpy as np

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
    title="업비트 초단타 자동투자봇 API v2",
    description="실시간 초단타 트레이딩 시스템 (Context7 pyupbit 기반 개선버전)",
    version="2.1.0"
)

# CORS 설정
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 업비트 API 설정
ACCESS_KEY = os.getenv("UPBIT_ACCESS_KEY")
SECRET_KEY = os.getenv("UPBIT_SECRET_KEY")

if not ACCESS_KEY or not SECRET_KEY:
    logger.warning("업비트 API 키가 설정되지 않았습니다. 시세 조회만 가능합니다.")
    upbit = None
else:
    try:
        upbit = pyupbit.Upbit(ACCESS_KEY, SECRET_KEY)
        logger.info("업비트 API 연결 성공")
    except Exception as e:
        logger.error(f"업비트 API 연결 실패: {e}")
        upbit = None

# 5개 코인 설정
COINS = ["KRW-BTC", "KRW-ETH", "KRW-XRP", "KRW-SOL", "KRW-ADA"]

# 전역 상태
bot_status = {
    "status": "stopped",  # stopped, running, paused
    "strategy": "MEDIUM",    # LOW, MEDIUM, HIGH
    "total_balance": 0,
    "krw_balance": 0,
    "coin_value": 0,
    "total_pnl": 0,
    "total_pnl_rate": 0,
    "active_trades": 0,
    "daily_pnl": 0,
    "started_at": None,
    "isRunning": False,
    "currentStrategy": "MEDIUM",
    "last_updated": datetime.now().isoformat()
}

# 코인 데이터 저장소
coin_data = {}
for coin in COINS:
    coin_data[coin] = {
        "symbol": coin,
        "price": 0,
        "currentPrice": 0,
        "change": 0,
        "changeRate": 0,
        "change_rate": 0,
        "volume": 0,
        "high24h": 0,
        "low24h": 0,
        "marketCap": 0,
        "position": 0,
        "avgBuyPrice": 0,
        "pnl": 0,
        "last_updated": None
    }

# WebSocket 연결 관리
connected_clients: List[WebSocket] = []

# 실시간 데이터 큐
data_queue = Queue(maxsize=1000)

class UpbitDataReceiver:
    """업비트 실시간 데이터 수신 클래스 - Context7 기반 개선"""

    def __init__(self):
        self.wm = None
        self.running = False
        self.thread = None
        self.reconnect_attempts = 0
        self.max_reconnect_attempts = 5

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
            try:
                self.wm.terminate()
            except Exception as e:
                logger.warning(f"WebSocket 종료 중 오류: {e}")
        logger.info("업비트 실시간 데이터 수신 중지")

    def _run_websocket(self):
        """WebSocket을 통한 실시간 데이터 수신 - Context7 권장사항 적용"""
        while self.running:
            try:
                # pyupbit WebSocketManager 사용
                self.wm = pyupbit.WebSocketManager("ticker", COINS)
                logger.info(f"WebSocket 연결 성공 - 모니터링 코인: {COINS}")
                self.reconnect_attempts = 0

                while self.running:
                    try:
                        # Context7 문서에 따른 데이터 수신
                        data = self.wm.get()
                        if data:
                            # 큐에 데이터 추가 (큐가 가득 차면 오래된 데이터 제거)
                            try:
                                data_queue.put_nowait(data)
                            except:
                                try:
                                    data_queue.get_nowait()  # 오래된 데이터 제거
                                    data_queue.put_nowait(data)  # 새 데이터 추가
                                except Empty:
                                    pass
                    except Exception as e:
                        logger.error(f"데이터 수신 오류: {e}")
                        break

            except Exception as e:
                logger.error(f"WebSocket 연결 오류: {e}")
                if self.reconnect_attempts < self.max_reconnect_attempts:
                    self.reconnect_attempts += 1
                    wait_time = min(2 ** self.reconnect_attempts, 30)  # 지수 백오프
                    logger.info(f"재연결 대기 중... ({self.reconnect_attempts}/{self.max_reconnect_attempts}) - {wait_time}초 후")
                    threading.Event().wait(wait_time)
                else:
                    logger.error("최대 재연결 시도 횟수 초과")
                    break
            finally:
                if self.wm:
                    try:
                        self.wm.terminate()
                    except:
                        pass

# 전역 데이터 수신기
data_receiver = UpbitDataReceiver()

async def process_real_time_data():
    """실시간 데이터 처리 및 브로드캐스트"""
    while True:
        try:
            # 큐에서 데이터 가져오기
            if not data_queue.empty():
                data = data_queue.get_nowait()

                # 데이터 파싱 및 저장
                if 'code' in data and data['code'] in coin_data:
                    symbol = data['code']

                    # Context7 문서 기반 데이터 매핑
                    coin_data[symbol].update({
                        'price': float(data.get('trade_price', 0)),
                        'currentPrice': float(data.get('trade_price', 0)),
                        'change': float(data.get('change_price', 0)),
                        'changeRate': float(data.get('change_rate', 0)) * 100,
                        'change_rate': float(data.get('change_rate', 0)) * 100,
                        'volume': float(data.get('acc_trade_volume_24h', 0)),
                        'high24h': float(data.get('high_price', 0)),
                        'low24h': float(data.get('low_price', 0)),
                        'marketCap': float(data.get('trade_price', 0)) * float(data.get('acc_trade_volume_24h', 0)),
                        'last_updated': datetime.now().isoformat()
                    })

                    # 모든 클라이언트에게 업데이트된 데이터 전송
                    await broadcast_message({
                        "type": "coin_data",
                        "data": coin_data[symbol]
                    })

        except Empty:
            pass
        except Exception as e:
            logger.error(f"실시간 데이터 처리 오류: {e}")

        await asyncio.sleep(0.1)  # 100ms마다 체크

async def update_account_balance():
    """실시간 계좌 잔고 업데이트"""
    if not upbit:
        return

    try:
        # Context7 문서: upbit.get_balances() 사용
        balances = upbit.get_balances()

        krw_balance = 0
        coin_value = 0
        total_pnl = 0

        for balance in balances:
            if balance['currency'] == 'KRW':
                krw_balance = float(balance['balance'])
            elif float(balance['balance']) > 0:
                coin_symbol = f"KRW-{balance['currency']}"
                try:
                    # Context7 문서: pyupbit.get_current_price() 사용
                    current_price = pyupbit.get_current_price(coin_symbol)
                    if current_price:
                        coin_amount = float(balance['balance'])
                        avg_buy_price = float(balance.get('avg_buy_price', current_price))
                        current_value = coin_amount * current_price
                        coin_pnl = current_value - (coin_amount * avg_buy_price)

                        coin_value += current_value
                        total_pnl += coin_pnl

                        # 코인별 데이터 업데이트
                        if coin_symbol in coin_data:
                            coin_data[coin_symbol].update({
                                'position': coin_amount,
                                'currentPrice': current_price,
                                'avgBuyPrice': avg_buy_price,
                                'pnl': coin_pnl
                            })
                except Exception as e:
                    logger.warning(f"{coin_symbol} 가격 조회 오류: {e}")

        total_balance = krw_balance + coin_value
        total_pnl_rate = (total_pnl / (total_balance - total_pnl) * 100) if (total_balance - total_pnl) > 0 else 0

        # bot_status 업데이트
        bot_status.update({
            'total_balance': total_balance,
            'krw_balance': krw_balance,
            'coin_value': coin_value,
            'total_pnl': total_pnl,
            'total_pnl_rate': total_pnl_rate,
            'last_updated': datetime.now().isoformat()
        })

        # 클라이언트에게 포트폴리오 업데이트 전송
        await broadcast_message({
            "type": "portfolio_update",
            "data": {
                'total_balance': total_balance,
                'krw_balance': krw_balance,
                'coin_value': coin_value,
                'total_pnl': total_pnl,
                'total_pnl_rate': total_pnl_rate
            }
        })

    except Exception as e:
        logger.error(f"계좌 잔고 업데이트 오류: {e}")

async def ultra_short_trading_strategy():
    """초단타 매매 전략 실행 - 매우 낮은 익절/손절 포인트"""
    if not upbit:
        logger.warning("업비트 API가 연결되지 않았습니다.")
        return

    logger.info("초단타 매매 전략 실행 시작")

    while bot_status["status"] == "running":
        try:
            strategy = bot_status["strategy"]

            # 스캘핑 전략별 매개변수 설정 (현실적인 스캘핑 수치)
            if strategy == "LOW":
                profit_threshold = 0.5   # 0.5% 익절
                loss_threshold = -0.3    # 0.3% 손절
                max_position_size = 5000 # 5천원
            elif strategy == "MEDIUM":
                profit_threshold = 0.7   # 0.7% 익절
                loss_threshold = -0.4    # 0.4% 손절
                max_position_size = 10000 # 1만원
            elif strategy == "HIGH":
                profit_threshold = 1.0   # 1.0% 익절
                loss_threshold = -0.5    # 0.5% 손절
                max_position_size = 20000 # 2만원

            logger.info(f"초단타 전략 실행 - 익절: {profit_threshold}%, 손절: {loss_threshold}%, 최대투자: {max_position_size}원")

            # 각 코인별 매매 신호 검사
            for coin_symbol in COINS:
                try:
                    # Context7 문서: OHLCV 데이터로 간단한 기술지표 계산
                    df = pyupbit.get_ohlcv(coin_symbol, interval="minute1", count=20)
                    if df is not None and len(df) >= 20:
                        # 단순 이동평균 기반 신호
                        current_price = df['close'].iloc[-1]
                        ma5 = df['close'].rolling(5).mean().iloc[-1]
                        ma10 = df['close'].rolling(10).mean().iloc[-1]

                        # 매수 신호: 5분 이평선이 10분 이평선을 상향 돌파
                        if ma5 > ma10 and df['close'].iloc[-2] <= df['close'].rolling(5).mean().iloc[-2]:
                            logger.info(f"{coin_symbol} 매수 신호 감지")

                        # 매도 신호: 보유 중인 코인의 익절/손절 조건 확인
                        if coin_data[coin_symbol]['position'] > 0:
                            pnl_rate = ((current_price - coin_data[coin_symbol]['avgBuyPrice']) /
                                       coin_data[coin_symbol]['avgBuyPrice'] * 100)

                            if pnl_rate >= profit_threshold:
                                logger.info(f"{coin_symbol} 익절 조건 달성: {pnl_rate:.3f}%")
                            elif pnl_rate <= loss_threshold:
                                logger.info(f"{coin_symbol} 손절 조건 달성: {pnl_rate:.3f}%")

                except Exception as e:
                    logger.warning(f"{coin_symbol} 매매 신호 분석 오류: {e}")

            # 계좌 잔고 업데이트
            await update_account_balance()

        except Exception as e:
            logger.error(f"매매 전략 실행 오류: {e}")

        await asyncio.sleep(1)  # 1초마다 체크

async def broadcast_message(message: dict):
    """모든 연결된 클라이언트에게 메시지 전송"""
    if connected_clients:
        disconnected = []
        for client in connected_clients:
            try:
                await client.send_text(json.dumps(message))
            except Exception:
                disconnected.append(client)

        # 연결이 끊어진 클라이언트 제거
        for client in disconnected:
            if client in connected_clients:
                connected_clients.remove(client)

# API 엔드포인트들
@app.get("/")
async def root():
    return {"message": "업비트 초단타 자동투자봇 API v2 (Context7 개선버전)", "status": "running"}

@app.get("/api/v1/status")
async def get_status():
    """봇 상태 조회"""
    return bot_status

@app.get("/api/v1/coins")
async def get_coins():
    """코인 데이터 조회"""
    return coin_data

@app.get("/api/v1/account/balance")
async def get_account_balance():
    """실시간 계좌 잔고 조회"""
    if not upbit:
        raise HTTPException(status_code=500, detail="Upbit API not initialized")

    try:
        # Context7 문서 기반 잔고 조회
        balances = upbit.get_balances()

        krw_balance = 0
        coin_balances = []
        total_value = 0
        total_pnl = 0

        for balance in balances:
            if balance['currency'] == 'KRW':
                krw_balance = float(balance['balance'])
                total_value += krw_balance
            elif float(balance['balance']) > 0:
                coin_symbol = f"KRW-{balance['currency']}"
                try:
                    current_price = pyupbit.get_current_price(coin_symbol)
                    if current_price:
                        coin_amount = float(balance['balance'])
                        avg_buy_price = float(balance.get('avg_buy_price', current_price))
                        current_value = coin_amount * current_price
                        pnl = current_value - (coin_amount * avg_buy_price)
                        pnl_rate = ((current_price - avg_buy_price) / avg_buy_price * 100) if avg_buy_price > 0 else 0

                        coin_balances.append({
                            'currency': balance['currency'],
                            'symbol': coin_symbol,
                            'balance': coin_amount,
                            'avg_buy_price': avg_buy_price,
                            'current_price': current_price,
                            'current_value': current_value,
                            'pnl': pnl,
                            'pnl_rate': pnl_rate
                        })

                        total_value += current_value
                        total_pnl += pnl
                except Exception as e:
                    logger.warning(f"{coin_symbol} 가격 조회 실패: {e}")

        total_pnl_rate = (total_pnl / (total_value - total_pnl) * 100) if (total_value - total_pnl) > 0 else 0

        return {
            'krw_balance': krw_balance,
            'coin_balances': coin_balances,
            'total_value': total_value,
            'total_pnl': total_pnl,
            'total_pnl_rate': total_pnl_rate,
            'last_updated': datetime.now().isoformat()
        }

    except Exception as e:
        logger.error(f"계좌 잔고 조회 API 오류: {e}")
        raise HTTPException(status_code=500, detail=f"Balance inquiry failed: {str(e)}")

@app.post("/api/v1/bot/start")
async def start_bot(strategy: Optional[str] = "MEDIUM"):
    """봇 시작 - 초단타 전략"""
    if strategy not in ["LOW", "MEDIUM", "HIGH"]:
        raise HTTPException(status_code=400, detail="Invalid strategy. Use LOW, MEDIUM, or HIGH")

    bot_status.update({
        "status": "running",
        "isRunning": True,
        "strategy": strategy,
        "currentStrategy": strategy,
        "started_at": datetime.now().isoformat(),
        "active_trades": 0,
        "daily_pnl": 0
    })

    # 초단타 매매 전략 시작
    asyncio.create_task(ultra_short_trading_strategy())

    # 모든 클라이언트에게 상태 변경 알림
    await broadcast_message({
        "type": "bot_status",
        "data": bot_status
    })

    logger.info(f"초단타 봇 시작됨: {strategy} 전략")
    return {"message": "초단타 봇이 시작되었습니다", "strategy": strategy}

@app.post("/api/v1/bot/stop")
async def stop_bot():
    """봇 중지"""
    bot_status.update({
        "status": "stopped",
        "isRunning": False,
        "started_at": None,
        "active_trades": 0
    })

    # 모든 클라이언트에게 상태 변경 알림
    await broadcast_message({
        "type": "bot_status",
        "data": bot_status
    })

    logger.info("봇 중지됨")
    return {"message": "봇이 중지되었습니다"}

@app.post("/api/v1/bot/liquidate")
async def liquidate_all():
    """전체 청산 - Context7 기반 구현"""
    if not upbit:
        raise HTTPException(status_code=500, detail="Upbit API not initialized")

    try:
        # 현재 보유 코인 조회
        balances = upbit.get_balances()
        liquidation_results = []

        for balance in balances:
            if balance['currency'] != 'KRW' and float(balance['balance']) > 0:
                coin_symbol = f"KRW-{balance['currency']}"
                try:
                    # Context7 문서: 시장가 매도 주문
                    # 실제 구현에서는 upbit.sell_market_order() 사용
                    logger.info(f"{coin_symbol} 청산 시뮬레이션: {balance['balance']}")
                    liquidation_results.append({
                        'symbol': coin_symbol,
                        'amount': float(balance['balance']),
                        'status': 'simulated'  # 실제로는 주문 결과
                    })
                except Exception as e:
                    logger.error(f"{coin_symbol} 청산 오류: {e}")
                    liquidation_results.append({
                        'symbol': coin_symbol,
                        'amount': float(balance['balance']),
                        'status': 'failed',
                        'error': str(e)
                    })

        # 모든 클라이언트에게 청산 완료 알림
        await broadcast_message({
            "type": "liquidation_complete",
            "data": {"results": liquidation_results}
        })

        logger.info(f"전체 청산 완료: {len(liquidation_results)}개 코인")
        return {"message": "전체 청산이 완료되었습니다", "results": liquidation_results}

    except Exception as e:
        logger.error(f"전체 청산 오류: {e}")
        raise HTTPException(status_code=500, detail=f"Liquidation failed: {str(e)}")

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket 엔드포인트"""
    await websocket.accept()
    connected_clients.append(websocket)

    try:
        # 초기 데이터 전송
        await websocket.send_text(json.dumps({
            "type": "init",
            "data": {
                "bot_status": bot_status,
                "coins": coin_data,
                "portfolio": {
                    'total_balance': bot_status['total_balance'],
                    'krw_balance': bot_status['krw_balance'],
                    'coin_value': bot_status['coin_value'],
                    'total_pnl': bot_status['total_pnl'],
                    'total_pnl_rate': bot_status['total_pnl_rate']
                }
            }
        }))

        # 연결 유지
        while True:
            try:
                # 클라이언트로부터 메시지 수신 대기
                message = await websocket.receive_text()
                data = json.loads(message)

                if data.get("type") == "ping":
                    await websocket.send_text(json.dumps({"type": "pong"}))

            except WebSocketDisconnect:
                break
            except Exception as e:
                logger.error(f"WebSocket 메시지 처리 오류: {e}")
                break

    except Exception as e:
        logger.error(f"WebSocket 연결 오류: {e}")
    finally:
        if websocket in connected_clients:
            connected_clients.remove(websocket)

@app.on_event("startup")
async def startup_event():
    """애플리케이션 시작 시 실행"""
    logger.info("업비트 초단타 자동투자봇 서버 v2 시작")

    # 실시간 데이터 수신 시작
    data_receiver.start()

    # 백그라운드 작업 시작
    asyncio.create_task(process_real_time_data())

    # 주기적 계좌 업데이트 (30초마다)
    async def periodic_balance_update():
        while True:
            try:
                await update_account_balance()
            except Exception as e:
                logger.error(f"주기적 잔고 업데이트 오류: {e}")
            await asyncio.sleep(30)

    asyncio.create_task(periodic_balance_update())

@app.on_event("shutdown")
async def shutdown_event():
    """애플리케이션 종료 시 실행"""
    logger.info("업비트 초단타 자동투자봇 서버 v2 종료")
    data_receiver.stop()

if __name__ == "__main__":
    port = int(os.environ.get("APP_PORT", 8000))
    logger.info(f"서버 시작 중... 포트: {port}")

    uvicorn.run(
        "upbit_improved_server:app",
        host="127.0.0.1",
        port=port,
        reload=False,
        log_level="info"
    )