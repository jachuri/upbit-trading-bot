"""
고성능 거래 엔진 서비스
"""
import asyncio
from decimal import Decimal
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from loguru import logger
import json

from ..models.trading import (
    TradingSignal, OrderRequest, OrderResponse, Portfolio,
    MarketData, TechnicalIndicators, RiskLevel, OrderSide, OrderStatus
)
from ..core.exchange import UpbitExchange
from .technical_analysis import TechnicalAnalysisService
from .risk_management import RiskManagementService
from ..core.config import settings, get_trading_symbols


class TradingEngine:
    """고성능 거래 엔진 클래스"""

    def __init__(self):
        self.exchange = UpbitExchange()
        self.technical_analysis = TechnicalAnalysisService()
        self.risk_management = RiskManagementService()

        # 상태 관리
        self.is_running = False
        self.active_orders: Dict[str, OrderResponse] = {}
        self.positions: Dict[str, Dict] = {}
        self.portfolio: Optional[Portfolio] = None

        # 시장 데이터 캐시
        self.market_data_cache: Dict[str, MarketData] = {}
        self.indicators_cache: Dict[str, TechnicalIndicators] = {}

        # 성능 메트릭
        self.execution_times: List[float] = []
        self.last_update_time: Optional[datetime] = None

    async def initialize(self) -> bool:
        """거래 엔진 초기화"""
        try:
            logger.info("거래 엔진 초기화 시작...")

            # 거래소 연결
            if not await self.exchange.initialize():
                logger.error("거래소 연결 실패")
                return False

            # 포트폴리오 초기화
            await self.update_portfolio()

            # 타겟 심볼 검증
            await self._validate_trading_symbols()

            logger.info("거래 엔진 초기화 완료")
            return True

        except Exception as e:
            logger.error(f"거래 엔진 초기화 실패: {e}")
            return False

    async def start_trading(self):
        """거래 시작"""
        if self.is_running:
            logger.warning("거래 엔진이 이미 실행 중입니다")
            return

        self.is_running = True
        logger.info("자동 거래 시작")

        try:
            # 병렬 실행으로 성능 최적화
            tasks = [
                self._market_data_monitor(),  # 시장 데이터 모니터링
                self._trading_loop(),         # 메인 거래 루프
                self._portfolio_monitor(),    # 포트폴리오 모니터링
                self._order_monitor()         # 주문 상태 모니터링
            ]

            await asyncio.gather(*tasks, return_exceptions=True)

        except Exception as e:
            logger.error(f"거래 실행 중 오류: {e}")
        finally:
            self.is_running = False
            logger.info("자동 거래 중지")

    async def stop_trading(self):
        """거래 중지"""
        self.is_running = False
        logger.info("거래 중지 요청")

    async def execute_order(self, order_request: OrderRequest) -> OrderResponse:
        """주문 실행 (1초 이내 목표)"""
        start_time = datetime.now()

        try:
            # 1. 주문 유효성 검증
            is_valid, error_msg = self.risk_management.validate_order(
                order_request, self.portfolio, self.positions
            )

            if not is_valid:
                logger.warning(f"주문 검증 실패: {error_msg}")
                return OrderResponse(
                    order_id="",
                    symbol=order_request.symbol,
                    side=order_request.side,
                    amount=order_request.amount,
                    status=OrderStatus.FAILED
                )

            # 2. 시장가 주문 실행
            if order_request.side == OrderSide.BUY:
                order_response = await self.exchange.place_market_buy_order(
                    order_request.symbol, order_request.amount
                )
            else:
                # 매도의 경우 보유 수량 계산 필요
                symbol_base = order_request.symbol.split('/')[0]
                if symbol_base not in self.positions:
                    raise Exception(f"{symbol_base} 보유 수량이 없습니다")

                quantity = self.positions[symbol_base]['quantity']
                order_response = await self.exchange.place_market_sell_order(
                    order_request.symbol, quantity
                )

            # 3. 활성 주문에 추가
            self.active_orders[order_response.order_id] = order_response

            # 4. 실행 시간 측정
            execution_time = (datetime.now() - start_time).total_seconds()
            self.execution_times.append(execution_time)

            logger.info(f"주문 실행 완료 ({execution_time:.3f}초): {order_response.order_id}")

            return order_response

        except Exception as e:
            logger.error(f"주문 실행 실패: {e}")
            return OrderResponse(
                order_id="",
                symbol=order_request.symbol,
                side=order_request.side,
                amount=order_request.amount,
                status=OrderStatus.FAILED
            )

    async def _market_data_monitor(self):
        """시장 데이터 모니터링 루프"""
        while self.is_running:
            try:
                start_time = datetime.now()

                # 모든 타겟 심볼의 시세 동시 조회
                symbols = get_trading_symbols()
                tickers = await self.exchange.get_tickers(symbols)

                # 캐시 업데이트
                for symbol, ticker in tickers.items():
                    self.market_data_cache[symbol] = ticker

                # OHLCV 데이터 조회 및 기술적 지표 계산
                await self._update_technical_indicators(symbols)

                self.last_update_time = datetime.now()

                # 업데이트 간격 조정
                elapsed = (datetime.now() - start_time).total_seconds()
                sleep_time = max(0, settings.MARKET_DATA_UPDATE_INTERVAL - elapsed)
                await asyncio.sleep(sleep_time)

            except Exception as e:
                logger.error(f"시장 데이터 모니터링 오류: {e}")
                await asyncio.sleep(1)

    async def _trading_loop(self):
        """메인 거래 루프"""
        while self.is_running:
            try:
                # 거래 중단 조건 확인
                should_stop, reason = self.risk_management.should_stop_trading(
                    self.portfolio, self.portfolio.risk_level
                )

                if should_stop:
                    logger.warning(f"거래 중단: {reason}")
                    await asyncio.sleep(60)  # 1분 대기 후 재확인
                    continue

                # 각 심볼별 거래 신호 분석
                await self._analyze_and_trade()

                await asyncio.sleep(settings.INDICATOR_CALCULATION_INTERVAL)

            except Exception as e:
                logger.error(f"거래 루프 오류: {e}")
                await asyncio.sleep(5)

    async def _analyze_and_trade(self):
        """신호 분석 및 거래 실행"""
        for symbol in get_trading_symbols():
            try:
                # 시장 데이터 및 기술적 지표 확인
                if symbol not in self.market_data_cache or symbol not in self.indicators_cache:
                    continue

                market_data = self.market_data_cache[symbol]
                indicators = self.indicators_cache[symbol]

                # 거래 신호 생성
                signal_data = self.technical_analysis.generate_trading_signal(
                    indicators, market_data.price
                )

                # 거래 신호가 있고 신뢰도가 높으면 주문 실행
                if (signal_data['recommendation'] in ['buy', 'sell'] and
                    signal_data['confidence'] > 0.6):

                    await self._execute_trading_signal(symbol, signal_data, market_data)

            except Exception as e:
                logger.error(f"신호 분석 및 거래 실행 오류 ({symbol}): {e}")

    async def _execute_trading_signal(self, symbol: str, signal_data: Dict,
                                    market_data: MarketData):
        """거래 신호에 따른 주문 실행"""
        try:
            recommendation = signal_data['recommendation']
            confidence = signal_data['confidence']

            # 포지션 크기 계산
            position_size = self.risk_management.calculate_position_size(
                self.portfolio, symbol, self.portfolio.risk_level, confidence
            )

            # 주문 요청 생성
            order_request = OrderRequest(
                symbol=symbol,
                side=OrderSide.BUY if recommendation == 'buy' else OrderSide.SELL,
                amount=position_size,
                risk_level=self.portfolio.risk_level
            )

            # 주문 실행
            order_response = await self.execute_order(order_request)

            if order_response.status != OrderStatus.FAILED:
                # 손절매/익절매 설정
                await self._set_stop_loss_take_profit(order_response, market_data.price)

                logger.info(f"거래 신호 실행 완료: {symbol} {recommendation} "
                          f"(신뢰도: {confidence:.2f}, 금액: {position_size}KRW)")

        except Exception as e:
            logger.error(f"거래 신호 실행 실패 ({symbol}): {e}")

    async def _set_stop_loss_take_profit(self, order: OrderResponse, entry_price: Decimal):
        """손절매/익절매 설정"""
        try:
            # 현재는 단순히 로깅만 (실제로는 지정가 주문으로 구현)
            stop_loss = self.risk_management.calculate_stop_loss_price(
                entry_price, order.side.value, self.portfolio.risk_level
            )
            take_profit = self.risk_management.calculate_take_profit_price(
                entry_price, order.side.value, self.portfolio.risk_level
            )

            logger.info(f"손절/익절 설정 ({order.symbol}): "
                       f"진입가 {entry_price}, 손절 {stop_loss}, 익절 {take_profit}")

        except Exception as e:
            logger.error(f"손절매/익절매 설정 실패: {e}")

    async def _update_technical_indicators(self, symbols: List[str]):
        """기술적 지표 업데이트"""
        try:
            for symbol in symbols:
                # OHLCV 데이터 조회
                ohlcv = await self.exchange.get_ohlcv(symbol, '1m', 100)

                if len(ohlcv) > 50:  # 충분한 데이터가 있을 때만
                    indicators = self.technical_analysis.calculate_all_indicators(ohlcv)
                    indicators.symbol = symbol
                    self.indicators_cache[symbol] = indicators

        except Exception as e:
            logger.error(f"기술적 지표 업데이트 실패: {e}")

    async def _portfolio_monitor(self):
        """포트폴리오 모니터링"""
        while self.is_running:
            try:
                await self.update_portfolio()
                await asyncio.sleep(30)  # 30초마다 업데이트

            except Exception as e:
                logger.error(f"포트폴리오 모니터링 오류: {e}")
                await asyncio.sleep(10)

    async def _order_monitor(self):
        """주문 상태 모니터링"""
        while self.is_running:
            try:
                # 활성 주문 상태 확인
                orders_to_remove = []

                for order_id, order in self.active_orders.items():
                    updated_order = await self.exchange.get_order_status(
                        order.symbol, order_id
                    )

                    if updated_order.status in [OrderStatus.FILLED, OrderStatus.CANCELLED]:
                        orders_to_remove.append(order_id)
                        logger.info(f"주문 완료: {order_id} ({updated_order.status.value})")

                # 완료된 주문 제거
                for order_id in orders_to_remove:
                    del self.active_orders[order_id]

                await asyncio.sleep(5)  # 5초마다 확인

            except Exception as e:
                logger.error(f"주문 모니터링 오류: {e}")
                await asyncio.sleep(10)

    async def update_portfolio(self):
        """포트폴리오 업데이트"""
        try:
            # 잔고 조회
            balance = await self.exchange.get_balance()

            # KRW 잔고
            total_krw = balance.get('KRW', Decimal('0'))
            available_krw = total_krw  # 단순화

            # 코인 포지션
            positions = {}
            total_value = total_krw

            for currency, amount in balance.items():
                if currency != 'KRW' and amount > 0:
                    positions[currency] = amount

                    # 현재 시세로 평가액 계산
                    symbol = f"{currency}/KRW"
                    if symbol in self.market_data_cache:
                        current_price = self.market_data_cache[symbol].price
                        total_value += amount * current_price

            # 포트폴리오 업데이트
            self.portfolio = Portfolio(
                total_krw=total_krw,
                available_krw=available_krw,
                positions=positions,
                total_value=total_value,
                risk_level=getattr(self.portfolio, 'risk_level', RiskLevel.LOW) if self.portfolio else RiskLevel.LOW
            )

        except Exception as e:
            logger.error(f"포트폴리오 업데이트 실패: {e}")

    async def _validate_trading_symbols(self):
        """거래 심볼 유효성 검증"""
        try:
            markets = self.exchange.exchange.markets
            invalid_symbols = []

            for symbol in get_trading_symbols():
                if symbol not in markets:
                    invalid_symbols.append(symbol)

            if invalid_symbols:
                logger.warning(f"유효하지 않은 거래 심볼: {invalid_symbols}")

        except Exception as e:
            logger.error(f"거래 심볼 검증 실패: {e}")

    async def get_performance_metrics(self) -> Dict:
        """성능 메트릭 조회"""
        try:
            avg_execution_time = (
                sum(self.execution_times[-100:]) / len(self.execution_times[-100:])
                if self.execution_times else 0.0
            )

            return {
                'is_running': self.is_running,
                'last_update': self.last_update_time.isoformat() if self.last_update_time else None,
                'active_orders_count': len(self.active_orders),
                'positions_count': len(self.positions),
                'avg_execution_time': round(avg_execution_time, 3),
                'total_orders_executed': len(self.execution_times),
                'market_data_symbols': len(self.market_data_cache),
                'indicators_symbols': len(self.indicators_cache)
            }

        except Exception as e:
            logger.error(f"성능 메트릭 조회 실패: {e}")
            return {}

    async def close(self):
        """거래 엔진 종료"""
        await self.stop_trading()
        await self.exchange.close()
        logger.info("거래 엔진 종료 완료")