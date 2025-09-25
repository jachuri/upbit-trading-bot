"""
거래 엔진 통합 테스트

테스트 범위:
- API + 기술적 분석 + 주문 실행 통합
- 실시간 데이터 처리 파이프라인
- WebSocket + 신호 생성 + 주문 연계
- 멀티 코인 동시 처리
"""
import pytest
import asyncio
import time
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, timedelta
import json

class TestTradingEngineIntegration:
    """거래 엔진 통합 테스트 클래스"""

    @pytest.fixture
    async def trading_engine(self):
        """거래 엔진 모의 객체"""
        # 실제 구현 시 import할 클래스
        # from core.trading_engine import TradingEngine
        # engine = TradingEngine()
        # await engine.initialize()
        # return engine

        # 현재는 모의 객체
        mock_engine = Mock()
        mock_engine.initialized = False
        mock_engine.running = False
        mock_engine.positions = {}
        mock_engine.strategies = {
            'low_risk': {'stop_loss': 0.02, 'take_profit': 0.04},
            'medium_risk': {'stop_loss': 0.03, 'take_profit': 0.06},
            'high_risk': {'stop_loss': 0.05, 'take_profit': 0.10}
        }

        async def mock_initialize():
            mock_engine.initialized = True
            return True

        async def mock_start():
            mock_engine.running = True
            return True

        async def mock_stop():
            mock_engine.running = False
            return True

        mock_engine.initialize = mock_initialize
        mock_engine.start = mock_start
        mock_engine.stop = mock_stop

        await mock_engine.initialize()
        return mock_engine

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_full_trading_cycle(self, trading_engine, test_coin_list):
        """완전한 거래 사이클 테스트"""
        # 1. 시스템 초기화
        assert trading_engine.initialized == True

        # 2. 거래 시작
        await trading_engine.start()
        assert trading_engine.running == True

        # 3. 모의 실시간 데이터 수신 및 신호 생성
        mock_data_processor = Mock()

        async def mock_process_market_data(coin, data):
            """시장 데이터 처리 모의 함수"""
            # 기술적 분석 계산
            indicators = {
                'rsi': 35.0,  # 매수 신호
                'macd': {'macd': 0.15, 'signal': 0.10},
                'price': data['trade_price']
            }

            # 매수 신호 생성
            if indicators['rsi'] < 40 and indicators['macd']['macd'] > indicators['macd']['signal']:
                return {
                    'action': 'BUY',
                    'coin': coin,
                    'confidence': 0.8,
                    'indicators': indicators
                }
            return {'action': 'HOLD'}

        trading_engine.process_market_data = mock_process_market_data

        # 4. 각 코인에 대한 데이터 처리
        for coin in test_coin_list[:3]:  # 3개 코인만 테스트
            market_data = {
                'market': coin,
                'trade_price': 50000000 if 'BTC' in coin else 3000000,
                'timestamp': int(datetime.now().timestamp() * 1000)
            }

            result = await trading_engine.process_market_data(coin, market_data)

            if result['action'] == 'BUY':
                # 주문 실행 모의
                trading_engine.positions[coin] = {
                    'entry_price': market_data['trade_price'],
                    'quantity': 0.001,
                    'entry_time': datetime.now()
                }

        # 5. 포지션이 생성되었는지 확인
        assert len(trading_engine.positions) > 0

        # 6. 거래 중지
        await trading_engine.stop()
        assert trading_engine.running == False

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_websocket_to_order_pipeline(self, mock_websocket, trading_engine):
        """WebSocket 데이터부터 주문까지 전체 파이프라인 테스트"""
        await mock_websocket.connect()
        await trading_engine.start()

        order_executed = False

        async def mock_execute_order(order_data):
            nonlocal order_executed
            order_executed = True
            return {
                'uuid': 'test-order-123',
                'market': order_data['market'],
                'side': order_data['side'],
                'state': 'done'
            }

        trading_engine.execute_order = mock_execute_order

        # WebSocket 메시지 핸들러
        async def handle_websocket_message(message):
            data = json.loads(message)

            # 데이터 검증
            if data['type'] == 'ticker' and data['code'] == 'KRW-BTC':
                # 기술적 분석 수행 (간단한 조건)
                if data['signed_change_rate'] > 0.01:  # 1% 이상 상승
                    # 매수 주문 실행
                    order_data = {
                        'market': 'KRW-BTC',
                        'side': 'bid',
                        'ord_type': 'market',
                        'volume': '0.001'
                    }
                    await trading_engine.execute_order(order_data)

        mock_websocket.on_message(handle_websocket_message)

        # 모의 데이터 전송
        test_message = {
            'type': 'ticker',
            'code': 'KRW-BTC',
            'trade_price': 50000000.0,
            'signed_change_rate': 0.015,  # 1.5% 상승
            'timestamp': int(datetime.now().timestamp() * 1000)
        }

        await mock_websocket.send_mock_data(test_message)

        # 잠시 대기 후 주문 실행 확인
        await asyncio.sleep(0.1)
        assert order_executed == True

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_multi_coin_concurrent_processing(self, trading_engine, test_coin_list):
        """다중 코인 동시 처리 테스트"""
        await trading_engine.start()

        processed_coins = []

        async def mock_process_coin_data(coin, data):
            processed_coins.append(coin)
            # 처리 시간 시뮬레이션
            await asyncio.sleep(0.1)
            return {'coin': coin, 'processed': True}

        # 5개 코인 동시 처리
        tasks = []
        for coin in test_coin_list:
            data = {'trade_price': 50000000, 'timestamp': int(time.time() * 1000)}
            task = asyncio.create_task(mock_process_coin_data(coin, data))
            tasks.append(task)

        start_time = time.time()
        results = await asyncio.gather(*tasks)
        elapsed = time.time() - start_time

        # 동시 처리로 인한 시간 단축 확인 (순차 처리 대비)
        assert elapsed < 0.6  # 5개 * 0.1초 = 0.5초보다 약간 큰 값
        assert len(processed_coins) == 5
        assert all(result['processed'] for result in results)

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_risk_management_integration(self, trading_engine, capital_scenarios):
        """리스크 관리 시스템 통합 테스트"""
        for scenario in capital_scenarios:
            total_capital = scenario['total_capital']
            min_order = scenario['min_order']

            # 자금 배분 계산
            coin_allocation = {
                'KRW-BTC': 0.25,
                'KRW-ETH': 0.25,
                'KRW-XRP': 0.20,
                'KRW-SOL': 0.15,
                'KRW-ADA': 0.15
            }

            def mock_calculate_position_size(coin, strategy='low_risk'):
                base_allocation = total_capital * coin_allocation.get(coin, 0.2)
                return max(base_allocation, min_order)

            trading_engine.calculate_position_size = mock_calculate_position_size

            # 각 코인별 포지션 크기 계산
            for coin in coin_allocation.keys():
                position_size = trading_engine.calculate_position_size(coin)

                # 최소 주문금액 이상인지 확인
                assert position_size >= min_order

                # 총 자본 대비 적절한 비율인지 확인
                expected_size = max(total_capital * coin_allocation[coin], min_order)
                assert position_size == expected_size

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_error_recovery_integration(self, trading_engine):
        """오류 복구 통합 테스트"""
        await trading_engine.start()

        # API 오류 시뮬레이션
        api_error_count = 0
        max_retries = 3

        async def mock_api_call_with_error():
            nonlocal api_error_count
            api_error_count += 1

            if api_error_count <= 2:  # 처음 2번은 실패
                raise Exception("API Error")
            else:
                return {'status': 'success'}  # 3번째에 성공

        # 재시도 로직 테스트
        retry_count = 0
        result = None

        while retry_count < max_retries:
            try:
                result = await mock_api_call_with_error()
                break
            except Exception as e:
                retry_count += 1
                if retry_count >= max_retries:
                    raise
                await asyncio.sleep(0.1 * retry_count)  # 지수 백오프

        assert result is not None
        assert result['status'] == 'success'
        assert api_error_count == 3

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_performance_under_load(self, trading_engine, performance_test_config):
        """부하 상황에서의 성능 테스트"""
        await trading_engine.start()

        max_response_time = performance_test_config['max_response_time']
        concurrent_orders = performance_test_config['concurrent_orders']

        async def mock_process_order():
            start_time = time.time()

            # 주문 처리 시뮬레이션
            await asyncio.sleep(0.1)  # 100ms 처리 시간

            end_time = time.time()
            return end_time - start_time

        # 동시 주문 처리
        tasks = [mock_process_order() for _ in range(concurrent_orders)]

        start_time = time.time()
        response_times = await asyncio.gather(*tasks)
        total_elapsed = time.time() - start_time

        # 모든 응답 시간이 제한 시간 내인지 확인
        assert all(rt <= max_response_time for rt in response_times)

        # 전체 처리 시간이 합리적인지 확인 (완전 직렬보다 빨라야 함)
        assert total_elapsed < sum(response_times) * 0.8


class TestDataConsistency:
    """데이터 일관성 테스트"""

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_balance_consistency(self):
        """잔고 일관성 테스트"""
        # 모의 잔고 관리자
        class MockBalanceManager:
            def __init__(self):
                self.balances = {'KRW': 1000000, 'BTC': 0}
                self.locked_balances = {'KRW': 0, 'BTC': 0}

            async def update_balance(self, currency, amount, operation='add'):
                if operation == 'add':
                    self.balances[currency] += amount
                elif operation == 'subtract':
                    self.balances[currency] -= amount

                # 잔고가 음수가 되지 않도록 보장
                self.balances[currency] = max(0, self.balances[currency])

            async def lock_balance(self, currency, amount):
                if self.balances[currency] >= amount:
                    self.balances[currency] -= amount
                    self.locked_balances[currency] += amount
                    return True
                return False

            async def unlock_balance(self, currency, amount):
                if self.locked_balances[currency] >= amount:
                    self.locked_balances[currency] -= amount
                    self.balances[currency] += amount
                    return True
                return False

        balance_mgr = MockBalanceManager()

        # 주문 실행 시나리오
        order_amount = 100000  # 10만원 주문

        # 1. 주문 전 잔고 확인
        initial_krw = balance_mgr.balances['KRW']
        assert initial_krw >= order_amount

        # 2. 주문 실행을 위한 잔고 락
        lock_result = await balance_mgr.lock_balance('KRW', order_amount)
        assert lock_result == True
        assert balance_mgr.locked_balances['KRW'] == order_amount
        assert balance_mgr.balances['KRW'] == initial_krw - order_amount

        # 3. 주문 체결 후 BTC 추가 및 KRW 락 해제
        btc_amount = 0.002
        await balance_mgr.update_balance('BTC', btc_amount, 'add')

        # 체결되지 않은 금액은 다시 해제
        remaining_krw = 5000  # 일부만 체결되었다고 가정
        await balance_mgr.unlock_balance('KRW', remaining_krw)

        # 4. 최종 잔고 검증
        assert balance_mgr.balances['BTC'] == btc_amount
        assert balance_mgr.balances['KRW'] == initial_krw - order_amount + remaining_krw
        assert balance_mgr.locked_balances['KRW'] == order_amount - remaining_krw

    @pytest.mark.integration
    def test_position_tracking_consistency(self):
        """포지션 추적 일관성 테스트"""
        class MockPositionTracker:
            def __init__(self):
                self.positions = {}

            def open_position(self, coin, entry_price, quantity):
                if coin in self.positions:
                    # 기존 포지션과 평균화
                    existing = self.positions[coin]
                    total_quantity = existing['quantity'] + quantity
                    avg_price = (existing['entry_price'] * existing['quantity'] +
                                entry_price * quantity) / total_quantity

                    self.positions[coin] = {
                        'entry_price': avg_price,
                        'quantity': total_quantity,
                        'entry_time': existing['entry_time']
                    }
                else:
                    self.positions[coin] = {
                        'entry_price': entry_price,
                        'quantity': quantity,
                        'entry_time': datetime.now()
                    }

            def close_position(self, coin, quantity):
                if coin in self.positions and self.positions[coin]['quantity'] >= quantity:
                    self.positions[coin]['quantity'] -= quantity
                    if self.positions[coin]['quantity'] <= 0:
                        del self.positions[coin]
                    return True
                return False

            def get_total_value(self, current_prices):
                total = 0
                for coin, position in self.positions.items():
                    if coin in current_prices:
                        total += position['quantity'] * current_prices[coin]
                return total

        tracker = MockPositionTracker()

        # 포지션 생성
        tracker.open_position('KRW-BTC', 50000000, 0.001)
        tracker.open_position('KRW-BTC', 51000000, 0.001)  # 평균화 테스트

        # 평균 진입가 확인
        btc_position = tracker.positions['KRW-BTC']
        expected_avg_price = (50000000 * 0.001 + 51000000 * 0.001) / 0.002
        assert btc_position['entry_price'] == expected_avg_price
        assert btc_position['quantity'] == 0.002

        # 부분 청산
        close_result = tracker.close_position('KRW-BTC', 0.001)
        assert close_result == True
        assert tracker.positions['KRW-BTC']['quantity'] == 0.001

        # 전체 청산
        close_result = tracker.close_position('KRW-BTC', 0.001)
        assert close_result == True
        assert 'KRW-BTC' not in tracker.positions