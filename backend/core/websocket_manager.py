"""
업비트 WebSocket 실시간 데이터 관리자
5개 코인 동시 모니터링 및 클라이언트 브로드캐스트
"""

import asyncio
import json
import websockets
from websockets.protocol import State
from typing import Dict, List, Set, Optional, Any
from datetime import datetime
import uuid
from fastapi import WebSocket

from config.settings import settings, TARGET_COINS
from backend.utils.logger import setup_logger, log_api_call


class WebSocketManager:
    """
    업비트 WebSocket 연결 및 클라이언트 관리
    """

    def __init__(self):
        self.logger = setup_logger()

        # 업비트 WebSocket 연결
        self.upbit_websocket = None
        self.is_connected = False

        # 클라이언트 WebSocket 연결들
        self.client_connections: Set[WebSocket] = set()

        # 실시간 데이터 저장
        self.live_data: Dict[str, Dict] = {}
        self.orderbook_data: Dict[str, Dict] = {}

        # 구독 정보
        self.subscribed_coins = TARGET_COINS['ALL']

        self.logger.info("🔗 WebSocket 매니저 인스턴스 생성")

    async def initialize(self):
        """WebSocket 매니저 초기화"""
        try:
            await self._connect_to_upbit()

            # 데이터 수신 및 브로드캐스트 태스크 시작
            asyncio.create_task(self._receive_upbit_data())
            asyncio.create_task(self._broadcast_to_clients())

            self.logger.info("✅ WebSocket 매니저 초기화 완료")
            return True

        except Exception as e:
            self.logger.error(f"❌ WebSocket 매니저 초기화 실패: {str(e)}")
            return False

    async def _connect_to_upbit(self):
        """업비트 WebSocket 연결"""
        try:
            # 업비트 WebSocket 구독 메시지 생성
            subscribe_message = [
                {
                    "ticket": str(uuid.uuid4())
                },
                {
                    "type": "ticker",
                    "codes": self.subscribed_coins
                },
                {
                    "type": "orderbook",
                    "codes": self.subscribed_coins
                },
                {
                    "type": "trade",
                    "codes": self.subscribed_coins
                }
            ]

            # WebSocket 연결
            self.upbit_websocket = await websockets.connect(
                settings.UPBIT_WEBSOCKET_URL,
                ping_interval=30,
                ping_timeout=10
            )

            # 구독 메시지 전송
            await self.upbit_websocket.send(json.dumps(subscribe_message))

            self.is_connected = True
            self.logger.info(f"🔗 업비트 WebSocket 연결 성공: {self.subscribed_coins}")

        except Exception as e:
            self.is_connected = False
            self.logger.error(f"❌ 업비트 WebSocket 연결 실패: {str(e)}")
            raise

    async def _receive_upbit_data(self):
        """업비트에서 실시간 데이터 수신"""
        reconnect_attempts = 0
        max_attempts = 5

        while True:
            try:
                if not self.upbit_websocket or self.upbit_websocket.state is State.CLOSED:
                    if reconnect_attempts < max_attempts:
                        self.logger.warning(f"🔄 WebSocket 재연결 시도 {reconnect_attempts + 1}/{max_attempts}")
                        await asyncio.sleep(5 * (reconnect_attempts + 1))  # 지수 백오프
                        await self._connect_to_upbit()
                        reconnect_attempts += 1
                        continue
                    else:
                        self.logger.error("❌ WebSocket 재연결 최대 시도 횟수 초과")
                        break

                # 데이터 수신
                message = await self.upbit_websocket.recv()
                data = json.loads(message)

                # 데이터 타입별 처리
                await self._process_upbit_data(data)

                # 성공적으로 데이터를 받았으므로 재연결 카운터 리셋
                reconnect_attempts = 0

            except websockets.exceptions.ConnectionClosed:
                self.is_connected = False
                self.logger.warning("⚠️ 업비트 WebSocket 연결 끊김")
                reconnect_attempts += 1

            except json.JSONDecodeError as e:
                self.logger.error(f"❌ JSON 파싱 오류: {str(e)}")
                continue

            except Exception as e:
                self.logger.error(f"❌ 데이터 수신 오류: {str(e)}")
                await asyncio.sleep(1)

    async def _process_upbit_data(self, data: Dict):
        """수신된 업비트 데이터 처리"""
        try:
            data_type = data.get('type', '')
            code = data.get('code', '')

            if not code or code not in self.subscribed_coins:
                return

            # 현재 시간 추가
            data['received_at'] = datetime.now().isoformat()

            if data_type == 'ticker':
                await self._process_ticker_data(code, data)

            elif data_type == 'orderbook':
                await self._process_orderbook_data(code, data)

            elif data_type == 'trade':
                await self._process_trade_data(code, data)

        except Exception as e:
            self.logger.error(f"❌ 데이터 처리 오류: {str(e)}")

    async def _process_ticker_data(self, code: str, data: Dict):
        """시세 데이터 처리"""
        try:
            # 필요한 필드만 추출하여 저장
            ticker_data = {
                'type': 'ticker',
                'code': code,
                'trade_price': data.get('trade_price', 0),         # 현재가
                'change': data.get('change', 'EVEN'),              # 전일 대비
                'change_rate': data.get('change_rate', 0),         # 변화율
                'change_price': data.get('change_price', 0),       # 변화액
                'opening_price': data.get('opening_price', 0),     # 시가
                'high_price': data.get('high_price', 0),           # 고가
                'low_price': data.get('low_price', 0),             # 저가
                'prev_closing_price': data.get('prev_closing_price', 0),  # 전일종가
                'acc_trade_volume_24h': data.get('acc_trade_volume_24h', 0),  # 24시간 거래량
                'acc_trade_price_24h': data.get('acc_trade_price_24h', 0),   # 24시간 거래대금
                'trade_volume': data.get('trade_volume', 0),       # 최근 거래량
                'timestamp': data.get('trade_timestamp', 0),       # 체결 시간
                'received_at': data.get('received_at')
            }

            # 실시간 데이터 업데이트
            if code not in self.live_data:
                self.live_data[code] = {}

            self.live_data[code].update(ticker_data)

        except Exception as e:
            self.logger.error(f"❌ {code} 시세 데이터 처리 오류: {str(e)}")

    async def _process_orderbook_data(self, code: str, data: Dict):
        """호가 데이터 처리"""
        try:
            # 매수/매도 호가 정보 처리
            orderbook_units = data.get('orderbook_units', [])

            orderbook_data = {
                'type': 'orderbook',
                'code': code,
                'total_ask_size': data.get('total_ask_size', 0),   # 총 매도 잔량
                'total_bid_size': data.get('total_bid_size', 0),   # 총 매수 잔량
                'timestamp': data.get('timestamp', 0),
                'received_at': data.get('received_at'),
                'units': []
            }

            # 호가 단위별 데이터 처리 (상위 10개만)
            for i, unit in enumerate(orderbook_units[:10]):
                orderbook_data['units'].append({
                    'level': i + 1,
                    'ask_price': unit.get('ask_price', 0),       # 매도 호가
                    'bid_price': unit.get('bid_price', 0),       # 매수 호가
                    'ask_size': unit.get('ask_size', 0),         # 매도 잔량
                    'bid_size': unit.get('bid_size', 0),         # 매수 잔량
                })

            self.orderbook_data[code] = orderbook_data

        except Exception as e:
            self.logger.error(f"❌ {code} 호가 데이터 처리 오류: {str(e)}")

    async def _process_trade_data(self, code: str, data: Dict):
        """체결 데이터 처리"""
        try:
            trade_data = {
                'type': 'trade',
                'code': code,
                'trade_price': data.get('trade_price', 0),         # 체결가
                'trade_volume': data.get('trade_volume', 0),       # 체결량
                'ask_bid': data.get('ask_bid', 'BID'),             # 매수/매도 구분
                'change': data.get('change', 'EVEN'),              # 변화
                'change_price': data.get('change_price', 0),       # 변화액
                'timestamp': data.get('timestamp', 0),             # 체결 시간
                'sequential_id': data.get('sequential_id', 0),     # 체결 번호
                'received_at': data.get('received_at')
            }

            # 최근 체결 데이터 업데이트 (최대 10개 유지)
            if code not in self.live_data:
                self.live_data[code] = {}

            if 'recent_trades' not in self.live_data[code]:
                self.live_data[code]['recent_trades'] = []

            self.live_data[code]['recent_trades'].insert(0, trade_data)
            self.live_data[code]['recent_trades'] = self.live_data[code]['recent_trades'][:10]

        except Exception as e:
            self.logger.error(f"❌ {code} 체결 데이터 처리 오류: {str(e)}")

    async def add_client(self, websocket: WebSocket):
        """새 클라이언트 WebSocket 연결 추가"""
        self.client_connections.add(websocket)

        # 환영 메시지 및 현재 데이터 전송
        welcome_message = {
            'type': 'welcome',
            'message': '업비트 초단타 자동투자봇 실시간 데이터 연결',
            'subscribed_coins': self.subscribed_coins,
            'timestamp': datetime.now().isoformat()
        }

        try:
            await websocket.send_text(json.dumps(welcome_message))

            # 현재 보유 중인 데이터 전송
            if self.live_data:
                current_data_message = {
                    'type': 'current_data',
                    'data': self.live_data,
                    'timestamp': datetime.now().isoformat()
                }
                await websocket.send_text(json.dumps(current_data_message))

        except Exception as e:
            self.logger.error(f"❌ 클라이언트 환영 메시지 전송 오류: {str(e)}")

    async def remove_client(self, websocket: WebSocket):
        """클라이언트 WebSocket 연결 제거"""
        self.client_connections.discard(websocket)

    async def _broadcast_to_clients(self):
        """클라이언트들에게 실시간 데이터 브로드캐스트"""
        while True:
            try:
                if not self.client_connections or not self.live_data:
                    await asyncio.sleep(0.1)
                    continue

                # 브로드캐스트할 데이터 준비
                broadcast_data = {
                    'type': 'live_update',
                    'data': self.live_data.copy(),
                    'orderbook': self.orderbook_data.copy(),
                    'timestamp': datetime.now().isoformat()
                }

                message = json.dumps(broadcast_data)

                # 연결이 끊어진 클라이언트 제거용
                disconnected_clients = set()

                # 모든 연결된 클라이언트에게 데이터 전송
                for client in self.client_connections.copy():
                    try:
                        await client.send_text(message)
                    except Exception as e:
                        self.logger.warning(f"⚠️ 클라이언트 전송 실패: {str(e)}")
                        disconnected_clients.add(client)

                # 끊어진 연결 정리
                self.client_connections -= disconnected_clients

                # 100ms마다 브로드캐스트 (10Hz)
                await asyncio.sleep(0.1)

            except Exception as e:
                self.logger.error(f"❌ 클라이언트 브로드캐스트 오류: {str(e)}")
                await asyncio.sleep(1)

    async def send_trading_update(self, update_data: Dict):
        """거래 업데이트 전송"""
        if not self.client_connections:
            return

        message = {
            'type': 'trading_update',
            'data': update_data,
            'timestamp': datetime.now().isoformat()
        }

        message_json = json.dumps(message)
        disconnected_clients = set()

        for client in self.client_connections.copy():
            try:
                await client.send_text(message_json)
            except Exception:
                disconnected_clients.add(client)

        self.client_connections -= disconnected_clients

    async def send_system_status(self, status_data: Dict):
        """시스템 상태 업데이트 전송"""
        if not self.client_connections:
            return

        message = {
            'type': 'system_status',
            'data': status_data,
            'timestamp': datetime.now().isoformat()
        }

        message_json = json.dumps(message)
        disconnected_clients = set()

        for client in self.client_connections.copy():
            try:
                await client.send_text(message_json)
            except Exception:
                disconnected_clients.add(client)

        self.client_connections -= disconnected_clients

    def is_connected_status(self) -> bool:
        """업비트 WebSocket 연결 상태 반환"""
        return (self.is_connected and
                self.upbit_websocket and
                self.upbit_websocket.state not in (State.CLOSED, State.CLOSING))

    def get_client_count(self) -> int:
        """연결된 클라이언트 수 반환"""
        return len(self.client_connections)

    def get_live_data(self, coin: str = None) -> Dict:
        """실시간 데이터 반환"""
        if coin:
            return self.live_data.get(coin, {})
        return self.live_data

    def get_orderbook_data(self, coin: str = None) -> Dict:
        """호가 데이터 반환"""
        if coin:
            return self.orderbook_data.get(coin, {})
        return self.orderbook_data

    async def close(self):
        """WebSocket 연결 종료"""
        try:
            self.is_connected = False

            # 업비트 WebSocket 연결 종료
            if self.upbit_websocket:
                await self.upbit_websocket.close()

            # 모든 클라이언트 연결 종료
            for client in self.client_connections.copy():
                try:
                    await client.close()
                except:
                    pass

            self.client_connections.clear()

            self.logger.info("✅ WebSocket 매니저 종료 완료")

        except Exception as e:
            self.logger.error(f"❌ WebSocket 매니저 종료 오류: {str(e)}")