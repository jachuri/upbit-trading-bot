"""
거래 엔진 테스트
"""
import pytest
import asyncio
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

from src.services.trading_engine import TradingEngine
from src.models.trading import OrderRequest, RiskLevel, OrderSide, Portfolio


class TestTradingEngine:
    """거래 엔진 테스트 클래스"""

    @pytest.fixture
    async def trading_engine(self):
        """테스트용 거래 엔진 인스턴스"""
        engine = TradingEngine()

        # 거래소 연결 모킹
        engine.exchange = AsyncMock()
        engine.exchange.initialize.return_value = True
        engine.exchange.is_connected = True

        # 포트폴리오 모킹
        engine.portfolio = Portfolio(
            total_krw=Decimal("100000"),
            available_krw=Decimal("100000"),
            positions={},
            total_value=Decimal("100000"),
            risk_level=RiskLevel.LOW
        )

        return engine

    @pytest.mark.asyncio
    async def test_initialization(self, trading_engine):
        """거래 엔진 초기화 테스트"""
        result = await trading_engine.initialize()
        assert result is True
        assert trading_engine.exchange.initialize.called

    @pytest.mark.asyncio
    async def test_execute_order_buy(self, trading_engine):
        """매수 주문 실행 테스트"""
        # 거래소 응답 모킹
        from src.models.trading import OrderResponse, OrderStatus
        mock_response = OrderResponse(
            order_id="test-order-1",
            symbol="BTC/KRW",
            side=OrderSide.BUY,
            amount=Decimal("50000"),
            status=OrderStatus.FILLED
        )

        trading_engine.exchange.place_market_buy_order.return_value = mock_response

        # 주문 요청
        order_request = OrderRequest(
            symbol="BTC/KRW",
            side=OrderSide.BUY,
            amount=Decimal("50000"),
            risk_level=RiskLevel.LOW
        )

        result = await trading_engine.execute_order(order_request)

        assert result.order_id == "test-order-1"
        assert result.status == OrderStatus.FILLED
        assert trading_engine.exchange.place_market_buy_order.called

    @pytest.mark.asyncio
    async def test_portfolio_update(self, trading_engine):
        """포트폴리오 업데이트 테스트"""
        # 잔고 모킹
        mock_balance = {
            'KRW': Decimal('150000'),
            'BTC': Decimal('0.001')
        }
        trading_engine.exchange.get_balance.return_value = mock_balance

        # 시장 데이터 모킹
        from src.models.trading import MarketData
        trading_engine.market_data_cache['BTC/KRW'] = MarketData(
            symbol='BTC/KRW',
            price=Decimal('50000000'),
            volume=Decimal('100'),
            change_24h=2.5,
            high_24h=Decimal('51000000'),
            low_24h=Decimal('49000000')
        )

        await trading_engine.update_portfolio()

        assert trading_engine.portfolio.total_krw == Decimal('150000')
        assert 'BTC' in trading_engine.portfolio.positions

    @pytest.mark.asyncio
    async def test_risk_validation(self, trading_engine):
        """리스크 검증 테스트"""
        # 큰 금액 주문으로 리스크 검증 실패 유도
        order_request = OrderRequest(
            symbol="BTC/KRW",
            side=OrderSide.BUY,
            amount=Decimal("200000"),  # 포트폴리오보다 큰 금액
            risk_level=RiskLevel.LOW
        )

        result = await trading_engine.execute_order(order_request)
        assert result.status.value == "failed"

    @pytest.mark.asyncio
    async def test_performance_metrics(self, trading_engine):
        """성능 메트릭 테스트"""
        # 몇 개의 실행 시간 추가
        trading_engine.execution_times = [0.1, 0.15, 0.12, 0.08]

        metrics = await trading_engine.get_performance_metrics()

        assert 'avg_execution_time' in metrics
        assert metrics['total_orders_executed'] == 4
        assert metrics['is_running'] is False


@pytest.mark.asyncio
async def test_technical_analysis_service():
    """기술적 분석 서비스 테스트"""
    from src.services.technical_analysis import TechnicalAnalysisService

    ta_service = TechnicalAnalysisService()

    # 테스트 데이터 (가격 데이터)
    test_prices = [100, 105, 110, 108, 112, 115, 113, 118, 120, 125,
                   123, 128, 130, 127, 132, 135, 133, 138, 140, 135]

    # RSI 계산 테스트
    rsi = ta_service.calculate_rsi(test_prices)
    assert 0 <= rsi <= 100

    # MACD 계산 테스트
    macd, signal, histogram = ta_service.calculate_macd(test_prices)
    assert isinstance(macd, float)
    assert isinstance(signal, float)

    # 볼린저 밴드 계산 테스트
    upper, middle, lower = ta_service.calculate_bollinger_bands(test_prices)
    assert upper > middle > lower


@pytest.mark.asyncio
async def test_risk_management_service():
    """리스크 관리 서비스 테스트"""
    from src.services.risk_management import RiskManagementService
    from src.models.trading import Portfolio, RiskLevel

    risk_service = RiskManagementService()

    # 테스트 포트폴리오
    portfolio = Portfolio(
        total_krw=Decimal("100000"),
        available_krw=Decimal("80000"),
        positions={},
        total_value=Decimal("100000"),
        risk_level=RiskLevel.MEDIUM
    )

    # 포지션 크기 계산 테스트
    position_size = risk_service.calculate_position_size(
        portfolio, "BTC/KRW", RiskLevel.MEDIUM, 0.8
    )
    assert position_size > 0
    assert position_size <= portfolio.available_krw

    # 손절매/익절매 가격 계산 테스트
    entry_price = Decimal("50000")
    stop_loss = risk_service.calculate_stop_loss_price(
        entry_price, "buy", RiskLevel.MEDIUM
    )
    take_profit = risk_service.calculate_take_profit_price(
        entry_price, "buy", RiskLevel.MEDIUM
    )

    assert stop_loss < entry_price  # 매수 포지션의 손절가는 진입가보다 낮아야 함
    assert take_profit > entry_price  # 매수 포지션의 익절가는 진입가보다 높아야 함


if __name__ == "__main__":
    pytest.main([__file__])