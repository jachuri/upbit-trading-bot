"""
업비트 API 모의 데이터 생성기

테스트에서 사용할 현실적인 업비트 API 응답 데이터를 생성합니다.
"""
import random
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any
import uuid

class UpbitMockDataGenerator:
    """업비트 모의 데이터 생성기"""

    def __init__(self):
        self.coins = ['KRW-BTC', 'KRW-ETH', 'KRW-XRP', 'KRW-SOL', 'KRW-ADA']
        self.base_prices = {
            'KRW-BTC': 50000000,   # 5천만원
            'KRW-ETH': 3000000,    # 300만원
            'KRW-XRP': 500,        # 500원
            'KRW-SOL': 100000,     # 10만원
            'KRW-ADA': 300         # 300원
        }
        self.current_prices = self.base_prices.copy()

    def generate_account_balance(self, krw_balance: float = 1000000) -> List[Dict]:
        """계좌 잔고 모의 데이터 생성"""
        balances = [{
            'currency': 'KRW',
            'balance': str(krw_balance),
            'locked': '0',
            'avg_buy_price': '0',
            'avg_buy_price_modified': False,
            'unit_currency': 'KRW'
        }]

        # 각 코인별 랜덤 잔고 생성 (일부는 0)
        for coin in self.coins:
            currency = coin.split('-')[1]
            if random.random() > 0.6:  # 40% 확률로 코인 보유
                balance = round(random.uniform(0.001, 0.1), 8)
                avg_price = self.base_prices[coin] * random.uniform(0.8, 1.2)

                balances.append({
                    'currency': currency,
                    'balance': str(balance),
                    'locked': str(balance * random.uniform(0, 0.1)),
                    'avg_buy_price': str(avg_price),
                    'avg_buy_price_modified': True,
                    'unit_currency': 'KRW'
                })

        return balances

    def generate_ticker_data(self, market: str) -> Dict:
        """시세 정보 모의 데이터 생성"""
        base_price = self.base_prices.get(market, 100000)

        # 가격 변동 시뮬레이션 (-5% ~ +5%)
        change_rate = random.uniform(-0.05, 0.05)
        trade_price = base_price * (1 + change_rate)

        # 현재 가격 업데이트
        self.current_prices[market] = trade_price

        change_price = trade_price - base_price

        return {
            'market': market,
            'trade_date': datetime.now().strftime('%Y%m%d'),
            'trade_time': datetime.now().strftime('%H%M%S'),
            'trade_date_kst': datetime.now().strftime('%Y%m%d'),
            'trade_time_kst': (datetime.now() + timedelta(hours=9)).strftime('%H%M%S'),
            'trade_timestamp': int(time.time() * 1000),
            'opening_price': base_price,
            'high_price': trade_price * random.uniform(1.0, 1.02),
            'low_price': trade_price * random.uniform(0.98, 1.0),
            'trade_price': trade_price,
            'prev_closing_price': base_price,
            'change': 'RISE' if change_price > 0 else 'FALL' if change_price < 0 else 'EVEN',
            'change_price': abs(change_price),
            'change_rate': abs(change_rate),
            'signed_change_price': change_price,
            'signed_change_rate': change_rate,
            'trade_volume': round(random.uniform(0.1, 10.0), 8),
            'acc_trade_price': random.uniform(1000000000, 50000000000),
            'acc_trade_price_24h': random.uniform(10000000000, 200000000000),
            'acc_trade_volume': random.uniform(1000, 50000),
            'acc_trade_volume_24h': random.uniform(10000, 100000),
            'highest_52_week_price': base_price * random.uniform(1.5, 3.0),
            'highest_52_week_date': (datetime.now() - timedelta(days=random.randint(1, 365))).strftime('%Y-%m-%d'),
            'lowest_52_week_price': base_price * random.uniform(0.3, 0.8),
            'lowest_52_week_date': (datetime.now() - timedelta(days=random.randint(1, 365))).strftime('%Y-%m-%d'),
            'timestamp': int(time.time() * 1000)
        }

    def generate_orderbook_data(self, market: str) -> Dict:
        """호가창 모의 데이터 생성"""
        current_price = self.current_prices.get(market, self.base_prices.get(market, 100000))

        orderbook_units = []

        # 15개 호가 생성
        for i in range(15):
            price_diff = current_price * 0.001 * (i + 1)  # 0.1% 간격

            ask_price = current_price + price_diff
            bid_price = current_price - price_diff

            ask_size = round(random.uniform(0.1, 10.0), 8)
            bid_size = round(random.uniform(0.1, 10.0), 8)

            orderbook_units.append({
                'ask_price': ask_price,
                'bid_price': bid_price,
                'ask_size': ask_size,
                'bid_size': bid_size
            })

        total_ask_size = sum(unit['ask_size'] for unit in orderbook_units)
        total_bid_size = sum(unit['bid_size'] for unit in orderbook_units)

        return {
            'market': market,
            'timestamp': int(time.time() * 1000),
            'total_ask_size': total_ask_size,
            'total_bid_size': total_bid_size,
            'orderbook_units': orderbook_units
        }

    def generate_order_response(self, order_data: Dict) -> Dict:
        """주문 응답 모의 데이터 생성"""
        order_uuid = str(uuid.uuid4())

        # 주문 상태 랜덤 결정 (95% 성공)
        states = ['wait', 'done', 'cancel']
        weights = [0.3, 0.65, 0.05]  # 30% 대기, 65% 완료, 5% 취소
        state = random.choices(states, weights=weights)[0]

        market = order_data.get('market', 'KRW-BTC')
        side = order_data.get('side', 'bid')
        ord_type = order_data.get('ord_type', 'limit')

        # 체결 정보
        if state == 'done':
            executed_volume = order_data.get('volume', '0.001')
            paid_fee = float(executed_volume) * 0.0005  # 0.05% 수수료
            locked_amount = '0'
            remaining_volume = '0'
        else:
            executed_volume = str(float(order_data.get('volume', '0.001')) * random.uniform(0, 0.5))
            paid_fee = float(executed_volume) * 0.0005
            locked_amount = order_data.get('price', '0') if ord_type == 'limit' else '0'
            remaining_volume = str(float(order_data.get('volume', '0.001')) - float(executed_volume))

        return {
            'uuid': order_uuid,
            'side': side,
            'ord_type': ord_type,
            'price': order_data.get('price'),
            'state': state,
            'market': market,
            'created_at': datetime.now().isoformat() + '+09:00',
            'volume': order_data.get('volume'),
            'remaining_volume': remaining_volume,
            'reserved_fee': str(paid_fee * 2),  # 예상 수수료
            'remaining_fee': str(paid_fee),
            'paid_fee': str(paid_fee),
            'locked': locked_amount,
            'executed_volume': executed_volume,
            'trades_count': 1 if state == 'done' else 0
        }

    def generate_websocket_ticker(self, market: str) -> Dict:
        """WebSocket 시세 메시지 생성"""
        ticker_data = self.generate_ticker_data(market)

        return {
            'type': 'ticker',
            'code': market,
            'opening_price': ticker_data['opening_price'],
            'high_price': ticker_data['high_price'],
            'low_price': ticker_data['low_price'],
            'trade_price': ticker_data['trade_price'],
            'prev_closing_price': ticker_data['prev_closing_price'],
            'acc_trade_price': ticker_data['acc_trade_price'],
            'change': ticker_data['change'],
            'change_price': ticker_data['change_price'],
            'signed_change_price': ticker_data['signed_change_price'],
            'change_rate': ticker_data['change_rate'],
            'signed_change_rate': ticker_data['signed_change_rate'],
            'ask_bid': random.choice(['ASK', 'BID']),
            'trade_volume': ticker_data['trade_volume'],
            'acc_trade_volume': ticker_data['acc_trade_volume'],
            'trade_date': ticker_data['trade_date'],
            'trade_time': ticker_data['trade_time'],
            'trade_timestamp': ticker_data['trade_timestamp'],
            'acc_ask_volume': ticker_data['acc_trade_volume'] * random.uniform(0.4, 0.6),
            'acc_bid_volume': ticker_data['acc_trade_volume'] * random.uniform(0.4, 0.6),
            'highest_52_week_price': ticker_data['highest_52_week_price'],
            'highest_52_week_date': ticker_data['highest_52_week_date'],
            'lowest_52_week_price': ticker_data['lowest_52_week_price'],
            'lowest_52_week_date': ticker_data['lowest_52_week_date'],
            'trade_status': None,
            'market_state': 'ACTIVE',
            'market_state_for_ios': None,
            'is_trading_suspended': False,
            'delisting_date': None,
            'market_warning': 'NONE',
            'timestamp': int(time.time() * 1000),
            'stream_type': 'REALTIME'
        }

    def generate_websocket_orderbook(self, market: str) -> Dict:
        """WebSocket 호가 메시지 생성"""
        orderbook_data = self.generate_orderbook_data(market)

        return {
            'type': 'orderbook',
            'code': market,
            'total_ask_size': orderbook_data['total_ask_size'],
            'total_bid_size': orderbook_data['total_bid_size'],
            'orderbook_units': orderbook_data['orderbook_units'],
            'timestamp': orderbook_data['timestamp'],
            'stream_type': 'REALTIME'
        }

    def generate_websocket_trade(self, market: str) -> Dict:
        """WebSocket 거래 메시지 생성"""
        current_price = self.current_prices.get(market, self.base_prices.get(market, 100000))
        trade_price = current_price * random.uniform(0.995, 1.005)  # ±0.5% 변동

        return {
            'type': 'trade',
            'code': market,
            'trade_price': trade_price,
            'trade_volume': round(random.uniform(0.001, 5.0), 8),
            'ask_bid': random.choice(['ASK', 'BID']),
            'prev_closing_price': self.base_prices[market],
            'change': 'RISE' if trade_price > self.base_prices[market] else 'FALL',
            'change_price': abs(trade_price - self.base_prices[market]),
            'trade_date': datetime.now().strftime('%Y%m%d'),
            'trade_time': datetime.now().strftime('%H%M%S'),
            'trade_timestamp': int(time.time() * 1000),
            'timestamp': int(time.time() * 1000),
            'sequential_id': random.randint(1000000, 9999999),
            'stream_type': 'REALTIME'
        }

    def generate_error_response(self, error_name: str = None, message: str = None) -> Dict:
        """오류 응답 생성"""
        error_types = {
            'ValidationError': '잘못된 요청입니다.',
            'InsufficientFundsError': '잔고가 부족합니다.',
            'TooManyApiRequests': 'API 요청 한도를 초과했습니다.',
            'AuthenticationError': '인증에 실패했습니다.',
            'MarketOrderNotSupported': '해당 마켓에서는 시장가 주문을 지원하지 않습니다.'
        }

        error_name = error_name or random.choice(list(error_types.keys()))
        message = message or error_types.get(error_name, '알 수 없는 오류입니다.')

        return {
            'error': {
                'name': error_name,
                'message': message
            }
        }

    def simulate_price_movement(self, market: str, volatility: float = 0.02):
        """가격 변동 시뮬레이션"""
        current_price = self.current_prices.get(market, self.base_prices.get(market, 100000))

        # 랜덤 워크로 가격 변동
        change_rate = random.gauss(0, volatility)  # 정규분포를 따르는 변동
        new_price = current_price * (1 + change_rate)

        # 극단적 변동 제한 (기본가의 50% ~ 200% 범위)
        base_price = self.base_prices.get(market, 100000)
        new_price = max(base_price * 0.5, min(new_price, base_price * 2.0))

        self.current_prices[market] = new_price
        return new_price

    def generate_candle_data(self, market: str, count: int = 100, unit: str = '1') -> List[Dict]:
        """캔들 데이터 생성 (기술적 분석용)"""
        candles = []
        current_time = datetime.now()

        # 시간 간격 설정 (분 단위)
        time_delta = {
            '1': 1, '3': 3, '5': 5, '15': 15, '30': 30, '60': 60, '240': 240, 'D': 1440
        }
        interval_minutes = time_delta.get(unit, 1)

        base_price = self.base_prices.get(market, 100000)
        current_price = base_price

        for i in range(count):
            timestamp = current_time - timedelta(minutes=interval_minutes * (count - i - 1))

            # 가격 변동 시뮬레이션
            change_rate = random.gauss(0, 0.01)  # 1% 표준편차
            new_price = current_price * (1 + change_rate)

            # OHLC 생성
            open_price = current_price
            close_price = new_price
            high_price = max(open_price, close_price) * random.uniform(1.0, 1.005)
            low_price = min(open_price, close_price) * random.uniform(0.995, 1.0)
            volume = random.uniform(10, 1000)

            candles.append({
                'market': market,
                'candle_date_time_utc': timestamp.isoformat(),
                'candle_date_time_kst': (timestamp + timedelta(hours=9)).isoformat(),
                'opening_price': open_price,
                'high_price': high_price,
                'low_price': low_price,
                'trade_price': close_price,
                'timestamp': int(timestamp.timestamp() * 1000),
                'candle_acc_trade_price': volume * (open_price + close_price) / 2,
                'candle_acc_trade_volume': volume,
                'unit': unit
            })

            current_price = new_price

        return candles


# 전역 인스턴스 생성
mock_data_generator = UpbitMockDataGenerator()