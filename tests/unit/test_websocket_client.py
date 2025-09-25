"""
WebSocket 클라이언트 단위 테스트

테스트 범위:
- 연결 관리 (연결, 재연결, 해제)
- 구독 관리 (채널 추가/제거)
- 메시지 처리 (파싱, 검증, 핸들링)
- 오류 처리 (연결 실패, 타임아웃)
"""
import pytest
import asyncio
import json
import time
from unittest.mock import Mock, AsyncMock, patch, MagicMock
from datetime import datetime

class TestWebSocketClient:
    """WebSocket 클라이언트 테스트 클래스"""

    @pytest.fixture
    async def websocket_client(self):
        """WebSocket 클라이언트 모의 객체"""
        # 실제 구현 시 import할 클래스
        # from websocket.upbit_websocket import UpbitWebSocketClient
        # client = UpbitWebSocketClient()
        # return client

        class MockWebSocketClient:
            def __init__(self):
                self.is_connected = False
                self.subscriptions = []
                self.message_handlers = []
                self.reconnect_attempts = 0
                self.max_reconnect_attempts = 3
                self.connection_url = "wss://api.upbit.com/websocket/v1"
                self.last_ping_time = None
                self.last_pong_time = None

            async def connect(self):
                """WebSocket 연결"""
                try:
                    # 연결 시뮬레이션
                    await asyncio.sleep(0.1)
                    self.is_connected = True
                    self.reconnect_attempts = 0
                    return True
                except Exception as e:
                    raise ConnectionError(f"연결 실패: {e}")

            async def disconnect(self):
                """연결 해제"""
                self.is_connected = False
                self.subscriptions.clear()

            async def subscribe(self, channels):
                """채널 구독"""
                if not self.is_connected:
                    raise RuntimeError("WebSocket이 연결되지 않음")

                new_subscriptions = []
                for channel in channels:
                    if channel not in self.subscriptions:
                        self.subscriptions.append(channel)
                        new_subscriptions.append(channel)

                return new_subscriptions

            async def unsubscribe(self, channels):
                """채널 구독 해제"""
                unsubscribed = []
                for channel in channels:
                    if channel in self.subscriptions:
                        self.subscriptions.remove(channel)
                        unsubscribed.append(channel)
                return unsubscribed

            def add_message_handler(self, handler):
                """메시지 핸들러 추가"""
                self.message_handlers.append(handler)

            async def send_message(self, message):
                """메시지 전송"""
                if not self.is_connected:
                    raise RuntimeError("WebSocket이 연결되지 않음")

                # 메시지 전송 시뮬레이션
                await asyncio.sleep(0.01)
                return True

            async def ping(self):
                """핑 전송"""
                if not self.is_connected:
                    return False

                self.last_ping_time = time.time()
                await asyncio.sleep(0.01)  # 네트워크 지연 시뮬레이션
                self.last_pong_time = time.time()
                return True

            async def handle_message(self, raw_message):
                """메시지 처리"""
                try:
                    if isinstance(raw_message, str):
                        message = json.loads(raw_message)
                    else:
                        message = raw_message

                    # 모든 핸들러에 메시지 전달
                    for handler in self.message_handlers:
                        await handler(message)

                    return True
                except json.JSONDecodeError:
                    return False

        return MockWebSocketClient()

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_websocket_connection(self, websocket_client):
        """WebSocket 연결 테스트"""
        # 초기 상태 확인
        assert websocket_client.is_connected == False

        # 연결 테스트
        result = await websocket_client.connect()
        assert result == True
        assert websocket_client.is_connected == True

        # 연결 해제 테스트
        await websocket_client.disconnect()
        assert websocket_client.is_connected == False

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_connection_failure_handling(self, websocket_client):
        """연결 실패 처리 테스트"""
        # 연결 실패 시뮬레이션
        original_connect = websocket_client.connect

        async def failing_connect():
            raise Exception("네트워크 오류")

        websocket_client.connect = failing_connect

        with pytest.raises(ConnectionError):
            await websocket_client.connect()

        # 연결 상태 확인
        assert websocket_client.is_connected == False

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_subscription_management(self, websocket_client):
        """구독 관리 테스트"""
        await websocket_client.connect()

        # 초기 구독 목록 확인
        assert len(websocket_client.subscriptions) == 0

        # 채널 구독
        channels = ['ticker.KRW-BTC', 'ticker.KRW-ETH', 'orderbook.KRW-XRP']
        subscribed = await websocket_client.subscribe(channels)

        assert len(subscribed) == 3
        assert set(websocket_client.subscriptions) == set(channels)

        # 중복 구독 테스트
        duplicate_channels = ['ticker.KRW-BTC', 'ticker.KRW-ADA']
        subscribed = await websocket_client.subscribe(duplicate_channels)

        assert len(subscribed) == 1  # KRW-ADA만 새로 구독
        assert 'ticker.KRW-ADA' in subscribed

        # 구독 해제
        unsubscribed = await websocket_client.unsubscribe(['ticker.KRW-BTC'])
        assert 'ticker.KRW-BTC' in unsubscribed
        assert 'ticker.KRW-BTC' not in websocket_client.subscriptions

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_subscription_without_connection(self, websocket_client):
        """연결되지 않은 상태에서 구독 시도"""
        # 연결하지 않고 구독 시도
        with pytest.raises(RuntimeError, match="WebSocket이 연결되지 않음"):
            await websocket_client.subscribe(['ticker.KRW-BTC'])

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_message_handling(self, websocket_client):
        """메시지 처리 테스트"""
        await websocket_client.connect()

        received_messages = []

        async def test_handler(message):
            received_messages.append(message)

        # 핸들러 등록
        websocket_client.add_message_handler(test_handler)

        # 테스트 메시지
        test_message = {
            'type': 'ticker',
            'code': 'KRW-BTC',
            'trade_price': 50000000,
            'timestamp': int(time.time() * 1000)
        }

        # 메시지 처리
        result = await websocket_client.handle_message(json.dumps(test_message))
        assert result == True
        assert len(received_messages) == 1
        assert received_messages[0] == test_message

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_invalid_message_handling(self, websocket_client):
        """잘못된 메시지 처리 테스트"""
        await websocket_client.connect()

        # 잘못된 JSON 메시지
        invalid_json = "{ invalid json }"
        result = await websocket_client.handle_message(invalid_json)
        assert result == False

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_multiple_message_handlers(self, websocket_client):
        """다중 메시지 핸들러 테스트"""
        await websocket_client.connect()

        handler1_messages = []
        handler2_messages = []

        async def handler1(message):
            handler1_messages.append(f"H1: {message.get('type', 'unknown')}")

        async def handler2(message):
            if message.get('type') == 'ticker':
                handler2_messages.append(f"H2: {message.get('code')}")

        # 핸들러 등록
        websocket_client.add_message_handler(handler1)
        websocket_client.add_message_handler(handler2)

        # 메시지 전송
        test_messages = [
            {'type': 'ticker', 'code': 'KRW-BTC'},
            {'type': 'orderbook', 'code': 'KRW-ETH'},
            {'type': 'ticker', 'code': 'KRW-XRP'}
        ]

        for message in test_messages:
            await websocket_client.handle_message(json.dumps(message))

        # 핸들러별 처리 결과 확인
        assert len(handler1_messages) == 3  # 모든 메시지 처리
        assert len(handler2_messages) == 2  # ticker 메시지만 처리

        assert "H1: ticker" in handler1_messages
        assert "H1: orderbook" in handler1_messages
        assert "H2: KRW-BTC" in handler2_messages
        assert "H2: KRW-XRP" in handler2_messages

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_ping_pong_mechanism(self, websocket_client):
        """핑퐁 메커니즘 테스트"""
        await websocket_client.connect()

        # 초기 상태
        assert websocket_client.last_ping_time is None
        assert websocket_client.last_pong_time is None

        # 핑 전송
        result = await websocket_client.ping()
        assert result == True
        assert websocket_client.last_ping_time is not None
        assert websocket_client.last_pong_time is not None

        # 핑퐁 시간 차이 확인
        ping_pong_delay = websocket_client.last_pong_time - websocket_client.last_ping_time
        assert 0 <= ping_pong_delay <= 0.1  # 100ms 이내

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_ping_without_connection(self, websocket_client):
        """연결되지 않은 상태에서 핑 테스트"""
        # 연결하지 않고 핑 시도
        result = await websocket_client.ping()
        assert result == False

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_message_sending(self, websocket_client):
        """메시지 전송 테스트"""
        await websocket_client.connect()

        # 구독 메시지 전송
        subscribe_message = {
            'ticket': 'test-ticket',
            'type': 'ticker',
            'codes': ['KRW-BTC', 'KRW-ETH']
        }

        result = await websocket_client.send_message(subscribe_message)
        assert result == True

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_send_message_without_connection(self, websocket_client):
        """연결되지 않은 상태에서 메시지 전송"""
        message = {'type': 'test'}

        with pytest.raises(RuntimeError, match="WebSocket이 연결되지 않음"):
            await websocket_client.send_message(message)


class TestWebSocketMessageProcessor:
    """WebSocket 메시지 처리기 테스트"""

    @pytest.fixture
    def message_processor(self):
        """메시지 처리기 모의 객체"""
        class MockMessageProcessor:
            def __init__(self):
                self.processed_messages = []
                self.error_count = 0

            def process_ticker(self, message):
                """시세 메시지 처리"""
                required_fields = ['code', 'trade_price', 'timestamp']
                if all(field in message for field in required_fields):
                    self.processed_messages.append({
                        'type': 'ticker',
                        'market': message['code'],
                        'price': float(message['trade_price']),
                        'timestamp': message['timestamp']
                    })
                    return True
                return False

            def process_orderbook(self, message):
                """호가 메시지 처리"""
                required_fields = ['code', 'orderbook_units']
                if all(field in message for field in required_fields):
                    self.processed_messages.append({
                        'type': 'orderbook',
                        'market': message['code'],
                        'units': len(message['orderbook_units']),
                        'timestamp': message.get('timestamp', int(time.time() * 1000))
                    })
                    return True
                return False

            def process_trade(self, message):
                """거래 메시지 처리"""
                required_fields = ['code', 'trade_price', 'trade_volume']
                if all(field in message for field in required_fields):
                    self.processed_messages.append({
                        'type': 'trade',
                        'market': message['code'],
                        'price': float(message['trade_price']),
                        'volume': float(message['trade_volume']),
                        'timestamp': message.get('timestamp', int(time.time() * 1000))
                    })
                    return True
                return False

            async def handle_message(self, raw_message):
                """메시지 라우팅 처리"""
                try:
                    if isinstance(raw_message, str):
                        message = json.loads(raw_message)
                    else:
                        message = raw_message

                    message_type = message.get('type', '').lower()

                    if message_type == 'ticker':
                        return self.process_ticker(message)
                    elif message_type == 'orderbook':
                        return self.process_orderbook(message)
                    elif message_type == 'trade':
                        return self.process_trade(message)
                    else:
                        self.error_count += 1
                        return False

                except (json.JSONDecodeError, KeyError) as e:
                    self.error_count += 1
                    return False

        return MockMessageProcessor()

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_ticker_message_processing(self, message_processor):
        """시세 메시지 처리 테스트"""
        ticker_message = {
            'type': 'ticker',
            'code': 'KRW-BTC',
            'trade_price': 50000000,
            'change': 'RISE',
            'change_rate': 0.02,
            'timestamp': int(time.time() * 1000)
        }

        result = await message_processor.handle_message(ticker_message)
        assert result == True

        processed = message_processor.processed_messages
        assert len(processed) == 1
        assert processed[0]['type'] == 'ticker'
        assert processed[0]['market'] == 'KRW-BTC'
        assert processed[0]['price'] == 50000000.0

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_orderbook_message_processing(self, message_processor):
        """호가 메시지 처리 테스트"""
        orderbook_message = {
            'type': 'orderbook',
            'code': 'KRW-ETH',
            'total_ask_size': 100.5,
            'total_bid_size': 80.3,
            'orderbook_units': [
                {'ask_price': 3100000, 'bid_price': 3099000, 'ask_size': 10, 'bid_size': 15},
                {'ask_price': 3101000, 'bid_price': 3098000, 'ask_size': 8, 'bid_size': 12}
            ],
            'timestamp': int(time.time() * 1000)
        }

        result = await message_processor.handle_message(orderbook_message)
        assert result == True

        processed = message_processor.processed_messages
        assert len(processed) == 1
        assert processed[0]['type'] == 'orderbook'
        assert processed[0]['market'] == 'KRW-ETH'
        assert processed[0]['units'] == 2

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_trade_message_processing(self, message_processor):
        """거래 메시지 처리 테스트"""
        trade_message = {
            'type': 'trade',
            'code': 'KRW-XRP',
            'trade_price': 500,
            'trade_volume': 1000,
            'ask_bid': 'BID',
            'timestamp': int(time.time() * 1000)
        }

        result = await message_processor.handle_message(trade_message)
        assert result == True

        processed = message_processor.processed_messages
        assert len(processed) == 1
        assert processed[0]['type'] == 'trade'
        assert processed[0]['market'] == 'KRW-XRP'
        assert processed[0]['price'] == 500.0
        assert processed[0]['volume'] == 1000.0

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_invalid_message_processing(self, message_processor):
        """잘못된 메시지 처리 테스트"""
        invalid_messages = [
            # 필수 필드 누락
            {'type': 'ticker', 'code': 'KRW-BTC'},  # trade_price 누락
            # 알 수 없는 메시지 타입
            {'type': 'unknown', 'data': 'test'},
            # 잘못된 JSON
            "{ invalid json }"
        ]

        initial_error_count = message_processor.error_count

        for message in invalid_messages:
            result = await message_processor.handle_message(message)
            assert result == False

        # 오류 카운트 증가 확인
        assert message_processor.error_count > initial_error_count

    @pytest.mark.unit
    @pytest.mark.asyncio
    async def test_batch_message_processing(self, message_processor):
        """배치 메시지 처리 테스트"""
        messages = [
            {'type': 'ticker', 'code': 'KRW-BTC', 'trade_price': 50000000, 'timestamp': 1000},
            {'type': 'ticker', 'code': 'KRW-ETH', 'trade_price': 3000000, 'timestamp': 1001},
            {'type': 'orderbook', 'code': 'KRW-XRP', 'orderbook_units': [{'ask_price': 500}], 'timestamp': 1002},
            {'type': 'trade', 'code': 'KRW-SOL', 'trade_price': 100000, 'trade_volume': 5, 'timestamp': 1003}
        ]

        successful_count = 0
        for message in messages:
            result = await message_processor.handle_message(message)
            if result:
                successful_count += 1

        assert successful_count == 4
        assert len(message_processor.processed_messages) == 4

        # 메시지 타입별 확인
        message_types = [msg['type'] for msg in message_processor.processed_messages]
        assert 'ticker' in message_types
        assert 'orderbook' in message_types
        assert 'trade' in message_types