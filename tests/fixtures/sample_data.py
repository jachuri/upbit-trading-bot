"""
테스트용 샘플 데이터

실제 테스트에서 사용할 정적 데이터들을 정의합니다.
"""
from datetime import datetime, timedelta

# 테스트 대상 코인 목록
TEST_COINS = ['KRW-BTC', 'KRW-ETH', 'KRW-XRP', 'KRW-SOL', 'KRW-ADA']

# 기본 가격 정보
BASE_PRICES = {
    'KRW-BTC': 50000000,   # 5천만원
    'KRW-ETH': 3000000,    # 300만원
    'KRW-XRP': 500,        # 500원
    'KRW-SOL': 100000,     # 10만원
    'KRW-ADA': 300         # 300원
}

# 자금 규모별 테스트 시나리오
CAPITAL_SCENARIOS = [
    {
        'name': '소액 투자',
        'total_capital': 50000,
        'min_order': 10000,
        'expected_positions': 5,
        'risk_level': 'low'
    },
    {
        'name': '중간 투자',
        'total_capital': 500000,
        'min_order': 10000,
        'expected_positions': 5,
        'risk_level': 'medium'
    },
    {
        'name': '대규모 투자',
        'total_capital': 5000000,
        'min_order': 10000,
        'expected_positions': 5,
        'risk_level': 'medium'
    },
    {
        'name': '초대형 투자',
        'total_capital': 50000000,
        'min_order': 10000,
        'expected_positions': 5,
        'risk_level': 'high'
    },
    {
        'name': '기관 수준',
        'total_capital': 500000000,
        'min_order': 10000,
        'expected_positions': 5,
        'risk_level': 'high'
    }
]

# 전략별 설정
STRATEGY_CONFIGS = {
    'low_risk': {
        'stop_loss': 0.02,      # 2%
        'take_profit': 0.04,    # 4%
        'max_positions': 2,
        'max_hold_time': 180,   # 3분
        'rsi_range': (30, 70),
        'position_multiplier': 0.5
    },
    'medium_risk': {
        'stop_loss': 0.03,      # 3%
        'take_profit': 0.06,    # 6%
        'max_positions': 3,
        'max_hold_time': 300,   # 5분
        'rsi_range': (25, 75),
        'position_multiplier': 0.7
    },
    'high_risk': {
        'stop_loss': 0.05,      # 5%
        'take_profit': 0.10,    # 10%
        'max_positions': 5,
        'max_hold_time': 600,   # 10분
        'rsi_range': (20, 80),
        'position_multiplier': 1.0
    }
}

# 코인별 배분 비율
COIN_ALLOCATION = {
    'KRW-BTC': 0.25,    # 25% - 최고 안정성
    'KRW-ETH': 0.25,    # 25% - 높은 안정성
    'KRW-XRP': 0.20,    # 20% - 높은 유동성
    'KRW-SOL': 0.15,    # 15% - 중간 리스크
    'KRW-ADA': 0.15,    # 15% - 중간 리스크
}

# 샘플 계좌 잔고
SAMPLE_ACCOUNT_BALANCE = [
    {
        'currency': 'KRW',
        'balance': '1000000.0',
        'locked': '0.0',
        'avg_buy_price': '0',
        'avg_buy_price_modified': False,
        'unit_currency': 'KRW'
    },
    {
        'currency': 'BTC',
        'balance': '0.02',
        'locked': '0.0',
        'avg_buy_price': '48000000',
        'avg_buy_price_modified': True,
        'unit_currency': 'KRW'
    }
]

# 샘플 시세 데이터
SAMPLE_TICKER_DATA = {
    'market': 'KRW-BTC',
    'trade_date': '20240924',
    'trade_time': '140000',
    'trade_date_kst': '20240924',
    'trade_time_kst': '230000',
    'opening_price': 49000000.0,
    'high_price': 51000000.0,
    'low_price': 48500000.0,
    'trade_price': 50000000.0,
    'prev_closing_price': 49000000.0,
    'change': 'RISE',
    'change_price': 1000000.0,
    'change_rate': 0.02040816326530612,
    'signed_change_price': 1000000.0,
    'signed_change_rate': 0.02040816326530612,
    'trade_volume': 0.1,
    'acc_trade_price': 25000000000.0,
    'acc_trade_price_24h': 180000000000.0,
    'acc_trade_volume': 500.0,
    'acc_trade_volume_24h': 3600.0,
    'timestamp': int(datetime.now().timestamp() * 1000)
}

# 샘플 호가창 데이터
SAMPLE_ORDERBOOK_DATA = {
    'market': 'KRW-BTC',
    'timestamp': int(datetime.now().timestamp() * 1000),
    'total_ask_size': 10.5,
    'total_bid_size': 8.2,
    'orderbook_units': [
        {'ask_price': 50100000.0, 'bid_price': 50000000.0, 'ask_size': 0.5, 'bid_size': 0.3},
        {'ask_price': 50200000.0, 'bid_price': 49900000.0, 'ask_size': 0.8, 'bid_size': 0.6},
        {'ask_price': 50300000.0, 'bid_price': 49800000.0, 'ask_size': 1.2, 'bid_size': 0.9},
        {'ask_price': 50400000.0, 'bid_price': 49700000.0, 'ask_size': 1.0, 'bid_size': 1.1},
        {'ask_price': 50500000.0, 'bid_price': 49600000.0, 'ask_size': 0.7, 'bid_size': 0.8}
    ]
}

# 샘플 기술적 지표 데이터
SAMPLE_TECHNICAL_INDICATORS = {
    'rsi': 45.5,
    'macd': {
        'macd': 0.15,
        'signal': 0.12,
        'histogram': 0.03
    },
    'bollinger_bands': {
        'upper': 51000000.0,
        'middle': 50000000.0,
        'lower': 49000000.0
    },
    'moving_averages': {
        'sma_5': 49800000.0,
        'sma_20': 49500000.0,
        'ema_12': 49900000.0,
        'ema_26': 49600000.0
    },
    'volume_indicators': {
        'volume_sma': 1500.0,
        'volume_ratio': 1.2
    }
}

# 샘플 WebSocket 메시지
SAMPLE_WEBSOCKET_MESSAGES = {
    'ticker': {
        'type': 'ticker',
        'code': 'KRW-BTC',
        'opening_price': 49000000.0,
        'high_price': 51000000.0,
        'low_price': 48500000.0,
        'trade_price': 50000000.0,
        'prev_closing_price': 49000000.0,
        'change': 'RISE',
        'change_price': 1000000.0,
        'signed_change_price': 1000000.0,
        'change_rate': 0.02040816326530612,
        'signed_change_rate': 0.02040816326530612,
        'trade_volume': 0.1,
        'acc_trade_volume': 3600.0,
        'trade_timestamp': int(datetime.now().timestamp() * 1000),
        'timestamp': int(datetime.now().timestamp() * 1000)
    },
    'orderbook': {
        'type': 'orderbook',
        'code': 'KRW-BTC',
        'total_ask_size': 10.5,
        'total_bid_size': 8.2,
        'orderbook_units': SAMPLE_ORDERBOOK_DATA['orderbook_units'],
        'timestamp': int(datetime.now().timestamp() * 1000)
    },
    'trade': {
        'type': 'trade',
        'code': 'KRW-BTC',
        'trade_price': 50000000.0,
        'trade_volume': 0.1,
        'ask_bid': 'BID',
        'prev_closing_price': 49000000.0,
        'change': 'RISE',
        'change_price': 1000000.0,
        'trade_timestamp': int(datetime.now().timestamp() * 1000),
        'timestamp': int(datetime.now().timestamp() * 1000)
    }
}

# 샘플 주문 데이터
SAMPLE_ORDERS = {
    'market_buy': {
        'market': 'KRW-BTC',
        'side': 'bid',
        'ord_type': 'market',
        'volume': '0.001',
        'price': None
    },
    'limit_buy': {
        'market': 'KRW-BTC',
        'side': 'bid',
        'ord_type': 'limit',
        'volume': '0.001',
        'price': '49000000'
    },
    'market_sell': {
        'market': 'KRW-BTC',
        'side': 'ask',
        'ord_type': 'market',
        'volume': '0.001',
        'price': None
    },
    'limit_sell': {
        'market': 'KRW-BTC',
        'side': 'ask',
        'ord_type': 'limit',
        'volume': '0.001',
        'price': '51000000'
    }
}

# 성능 테스트 설정
PERFORMANCE_TEST_CONFIG = {
    'max_response_time': 1.0,       # 1초
    'concurrent_orders': 5,         # 동시 주문 수
    'test_duration': 60,            # 60초
    'memory_limit_mb': 512,         # 512MB
    'cpu_limit_percent': 30,        # 30%
    'websocket_messages_per_sec': 100,  # 초당 100개 메시지
    'api_calls_per_sec': 10         # 초당 10개 API 호출
}

# 오류 테스트 시나리오
ERROR_SCENARIOS = [
    {
        'name': '잔고 부족',
        'error_type': 'InsufficientFundsError',
        'http_status': 400,
        'message': '주문 가능 금액이 부족합니다.'
    },
    {
        'name': 'API 한도 초과',
        'error_type': 'TooManyApiRequests',
        'http_status': 429,
        'message': 'API 요청 한도를 초과했습니다.'
    },
    {
        'name': '인증 실패',
        'error_type': 'AuthenticationError',
        'http_status': 401,
        'message': '인증에 실패했습니다.'
    },
    {
        'name': '잘못된 요청',
        'error_type': 'ValidationError',
        'http_status': 400,
        'message': '요청 파라미터가 올바르지 않습니다.'
    },
    {
        'name': '서버 오류',
        'error_type': 'InternalServerError',
        'http_status': 500,
        'message': '서버 내부 오류가 발생했습니다.'
    }
]

# 시장 상황별 테스트 시나리오
MARKET_SCENARIOS = {
    'bull_market': {
        'description': '강세장 - 지속적 상승',
        'price_change_range': (0.01, 0.05),  # 1-5% 상승
        'volatility': 0.02,
        'volume_multiplier': 1.5
    },
    'bear_market': {
        'description': '약세장 - 지속적 하락',
        'price_change_range': (-0.05, -0.01),  # 1-5% 하락
        'volatility': 0.03,
        'volume_multiplier': 1.2
    },
    'sideways_market': {
        'description': '횡보장 - 가격 정체',
        'price_change_range': (-0.01, 0.01),  # ±1%
        'volatility': 0.01,
        'volume_multiplier': 0.8
    },
    'high_volatility': {
        'description': '고변동성 - 급등락',
        'price_change_range': (-0.1, 0.1),  # ±10%
        'volatility': 0.08,
        'volume_multiplier': 2.0
    }
}

# 봇 상태 시나리오
BOT_STATE_SCENARIOS = [
    {
        'name': 'normal_operation',
        'description': '정상 운영',
        'active': True,
        'positions': 3,
        'daily_pnl': 0.02,
        'error_count': 0
    },
    {
        'name': 'high_loss',
        'description': '높은 손실 상황',
        'active': True,
        'positions': 1,
        'daily_pnl': -0.04,
        'error_count': 2
    },
    {
        'name': 'emergency_stop',
        'description': '비상 정지',
        'active': False,
        'positions': 0,
        'daily_pnl': -0.05,
        'error_count': 5
    },
    {
        'name': 'recovery_mode',
        'description': '복구 모드',
        'active': True,
        'positions': 1,
        'daily_pnl': -0.02,
        'error_count': 1
    }
]