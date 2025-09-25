"""
pytest 설정 및 공통 픽스처
"""
import pytest
import asyncio
import json
import os
import sys
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, timedelta
from typing import Dict, List, Any

# 프로젝트 루트 경로 추가
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../backend/src'))

# 테스트용 환경 변수 설정
os.environ['TESTING'] = 'true'
os.environ['UPBIT_ACCESS_KEY'] = 'test_access_key'
os.environ['UPBIT_SECRET_KEY'] = 'test_secret_key'

@pytest.fixture
def event_loop():
    """비동기 테스트를 위한 이벤트 루프"""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()

@pytest.fixture
def mock_upbit_api():
    """업비트 API 모의 객체"""
    mock_api = Mock()
    mock_api.get_balances.return_value = [
        {
            'currency': 'KRW',
            'balance': '1000000.0',
            'locked': '0.0',
            'avg_buy_price': '0',
            'avg_buy_price_modified': False,
            'unit_currency': 'KRW'
        }
    ]
    mock_api.get_ticker.return_value = {
        'market': 'KRW-BTC',
        'trade_price': 50000000.0,
        'change': 'RISE',
        'change_rate': 0.02,
        'signed_change_rate': 0.02,
        'change_price': 980000.0
    }
    return mock_api

@pytest.fixture
def mock_websocket_data():
    """실시간 데이터 모의 객체"""
    return {
        'type': 'ticker',
        'code': 'KRW-BTC',
        'trade_price': 50000000.0,
        'timestamp': int(datetime.now().timestamp() * 1000),
        'acc_trade_volume_24h': 1000.5,
        'signed_change_rate': 0.02
    }

@pytest.fixture
def sample_trading_strategy():
    """테스트용 거래 전략"""
    return {
        'name': 'low_risk',
        'stop_loss': 0.02,  # 2%
        'take_profit': 0.04,  # 4%
        'max_positions': 2,
        'max_hold_time': 180,  # 3분
        'rsi_range': (30, 70)
    }

@pytest.fixture
def mock_technical_indicators():
    """기술적 지표 모의 데이터"""
    return {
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
        }
    }

@pytest.fixture
def sample_order_data():
    """샘플 주문 데이터"""
    return {
        'market': 'KRW-BTC',
        'side': 'bid',
        'ord_type': 'market',
        'volume': '0.001',
        'price': None
    }

@pytest.fixture
def performance_test_config():
    """성능 테스트 설정"""
    return {
        'max_response_time': 1.0,  # 1초
        'concurrent_orders': 5,
        'test_duration': 60,  # 60초
        'memory_limit_mb': 512,
        'cpu_limit_percent': 30
    }

@pytest.fixture
def test_coin_list():
    """테스트 대상 코인 목록"""
    return ['KRW-BTC', 'KRW-ETH', 'KRW-XRP', 'KRW-SOL', 'KRW-ADA']

@pytest.fixture
def capital_scenarios():
    """자금 규모별 테스트 시나리오"""
    return [
        {'total_capital': 50000, 'min_order': 10000},    # 5만원
        {'total_capital': 500000, 'min_order': 10000},   # 50만원
        {'total_capital': 5000000, 'min_order': 10000},  # 500만원
        {'total_capital': 50000000, 'min_order': 10000}, # 5천만원
        {'total_capital': 500000000, 'min_order': 10000} # 5억원
    ]

class MockWebSocketClient:
    """WebSocket 클라이언트 모의 객체"""

    def __init__(self):
        self.connected = False
        self.subscriptions = []
        self.message_callbacks = []

    async def connect(self):
        self.connected = True
        return True

    async def disconnect(self):
        self.connected = False

    async def subscribe(self, channels):
        self.subscriptions.extend(channels)

    def on_message(self, callback):
        self.message_callbacks.append(callback)

    async def send_mock_data(self, data):
        for callback in self.message_callbacks:
            await callback(json.dumps(data))

@pytest.fixture
def mock_websocket():
    """WebSocket 모의 객체 픽스처"""
    return MockWebSocketClient()

def pytest_configure(config):
    """pytest 전역 설정"""
    # 테스트 마커 등록
    config.addinivalue_line(
        "markers", "unit: 단위 테스트"
    )
    config.addinivalue_line(
        "markers", "integration: 통합 테스트"
    )
    config.addinivalue_line(
        "markers", "performance: 성능 테스트"
    )
    config.addinivalue_line(
        "markers", "slow: 실행 시간이 긴 테스트"
    )
    config.addinivalue_line(
        "markers", "websocket: WebSocket 관련 테스트"
    )

def pytest_collection_modifyitems(config, items):
    """테스트 아이템 수정 (slow 마커 자동 추가)"""
    for item in items:
        # performance 마커가 있으면 slow 마커도 추가
        if item.get_closest_marker("performance"):
            item.add_marker(pytest.mark.slow)