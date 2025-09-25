"""
업비트 거래소 연동 클래스
"""
import asyncio
import ccxt.async_support as ccxt
from decimal import Decimal
from typing import Dict, List, Optional, Any
from datetime import datetime
from loguru import logger

from .config import settings
from ..models.trading import MarketData, OrderResponse, OrderStatus, OrderSide


class UpbitExchange:
    """업비트 거래소 비동기 클래스"""

    def __init__(self):
        self.exchange: Optional[ccxt.upbit] = None
        self.is_connected = False
        self.last_error: Optional[str] = None

    async def initialize(self) -> bool:
        """거래소 연결 초기화"""
        try:
            self.exchange = ccxt.upbit({
                'apiKey': settings.UPBIT_ACCESS_KEY,
                'secret': settings.UPBIT_SECRET_KEY,
                'sandbox': settings.UPBIT_SANDBOX,
                'enableRateLimit': True,
                'rateLimit': 100,  # 100ms 간격
                'options': {
                    'createMarketBuyOrderRequiresPrice': False,
                }
            })

            # 연결 테스트
            await self.exchange.load_markets()
            balance = await self.exchange.fetch_balance()

            self.is_connected = True
            logger.info(f"업비트 거래소 연결 성공 (Sandbox: {settings.UPBIT_SANDBOX})")
            return True

        except Exception as e:
            self.last_error = str(e)
            logger.error(f"업비트 거래소 연결 실패: {e}")
            self.is_connected = False
            return False

    async def close(self):
        """거래소 연결 종료"""
        if self.exchange:
            await self.exchange.close()
            self.is_connected = False
            logger.info("업비트 거래소 연결 종료")

    async def get_balance(self) -> Dict[str, Decimal]:
        """잔고 조회"""
        try:
            if not self.is_connected:
                raise Exception("거래소가 연결되지 않았습니다")

            balance = await self.exchange.fetch_balance()
            result = {}

            for currency, amount in balance['total'].items():
                if amount > 0:
                    result[currency] = Decimal(str(amount))

            return result

        except Exception as e:
            logger.error(f"잔고 조회 실패: {e}")
            raise

    async def get_ticker(self, symbol: str) -> MarketData:
        """현재 시세 조회"""
        try:
            if not self.is_connected:
                raise Exception("거래소가 연결되지 않았습니다")

            ticker = await self.exchange.fetch_ticker(symbol)

            return MarketData(
                symbol=symbol,
                price=Decimal(str(ticker['last'])),
                volume=Decimal(str(ticker['baseVolume'])),
                change_24h=ticker['percentage'] or 0.0,
                high_24h=Decimal(str(ticker['high'])),
                low_24h=Decimal(str(ticker['low'])),
                timestamp=datetime.now()
            )

        except Exception as e:
            logger.error(f"시세 조회 실패 ({symbol}): {e}")
            raise

    async def get_tickers(self, symbols: List[str]) -> Dict[str, MarketData]:
        """여러 심볼 시세 동시 조회"""
        try:
            # 병렬로 시세 조회
            tasks = [self.get_ticker(symbol) for symbol in symbols]
            results = await asyncio.gather(*tasks, return_exceptions=True)

            ticker_data = {}
            for symbol, result in zip(symbols, results):
                if isinstance(result, Exception):
                    logger.error(f"시세 조회 실패 ({symbol}): {result}")
                    continue
                ticker_data[symbol] = result

            return ticker_data

        except Exception as e:
            logger.error(f"다중 시세 조회 실패: {e}")
            raise

    async def get_orderbook(self, symbol: str, limit: int = 10) -> Dict[str, Any]:
        """호가창 조회"""
        try:
            if not self.is_connected:
                raise Exception("거래소가 연결되지 않았습니다")

            orderbook = await self.exchange.fetch_order_book(symbol, limit)
            return {
                'symbol': symbol,
                'bids': [[Decimal(str(price)), Decimal(str(amount))] for price, amount in orderbook['bids']],
                'asks': [[Decimal(str(price)), Decimal(str(amount))] for price, amount in orderbook['asks']],
                'timestamp': datetime.now()
            }

        except Exception as e:
            logger.error(f"호가창 조회 실패 ({symbol}): {e}")
            raise

    async def place_market_buy_order(self, symbol: str, amount_krw: Decimal) -> OrderResponse:
        """시장가 매수 주문"""
        try:
            if not self.is_connected:
                raise Exception("거래소가 연결되지 않았습니다")

            # 최소 주문 금액 확인 (업비트는 5000원 이상)
            if amount_krw < 5000:
                raise Exception("최소 주문 금액은 5000원입니다")

            # 시장가 매수 주문 실행
            order = await self.exchange.create_market_buy_order(
                symbol=symbol,
                amount=None,
                price=None,
                params={'quoteOrderQty': float(amount_krw)}
            )

            return OrderResponse(
                order_id=order['id'],
                symbol=symbol,
                side=OrderSide.BUY,
                amount=amount_krw,
                price=None,  # 시장가
                status=self._convert_order_status(order['status']),
                timestamp=datetime.now(),
                filled_amount=Decimal(str(order.get('filled', 0))),
                fee=Decimal(str(order.get('fee', {}).get('cost', 0)))
            )

        except Exception as e:
            logger.error(f"시장가 매수 주문 실패 ({symbol}, {amount_krw}KRW): {e}")
            raise

    async def place_market_sell_order(self, symbol: str, quantity: Decimal) -> OrderResponse:
        """시장가 매도 주문"""
        try:
            if not self.is_connected:
                raise Exception("거래소가 연결되지 않았습니다")

            # 시장가 매도 주문 실행
            order = await self.exchange.create_market_sell_order(
                symbol=symbol,
                amount=float(quantity)
            )

            return OrderResponse(
                order_id=order['id'],
                symbol=symbol,
                side=OrderSide.SELL,
                amount=Decimal(str(order.get('cost', 0))),
                price=None,  # 시장가
                status=self._convert_order_status(order['status']),
                timestamp=datetime.now(),
                filled_amount=Decimal(str(order.get('filled', 0))),
                fee=Decimal(str(order.get('fee', {}).get('cost', 0)))
            )

        except Exception as e:
            logger.error(f"시장가 매도 주문 실패 ({symbol}, {quantity}): {e}")
            raise

    async def place_limit_order(self, symbol: str, side: OrderSide,
                               amount: Decimal, price: Decimal) -> OrderResponse:
        """지정가 주문"""
        try:
            if not self.is_connected:
                raise Exception("거래소가 연결되지 않았습니다")

            if side == OrderSide.BUY:
                order = await self.exchange.create_limit_buy_order(
                    symbol=symbol,
                    amount=float(amount),
                    price=float(price)
                )
            else:
                order = await self.exchange.create_limit_sell_order(
                    symbol=symbol,
                    amount=float(amount),
                    price=float(price)
                )

            return OrderResponse(
                order_id=order['id'],
                symbol=symbol,
                side=side,
                amount=amount if side == OrderSide.SELL else amount * price,
                price=price,
                status=self._convert_order_status(order['status']),
                timestamp=datetime.now(),
                filled_amount=Decimal(str(order.get('filled', 0))),
                fee=Decimal(str(order.get('fee', {}).get('cost', 0)))
            )

        except Exception as e:
            logger.error(f"지정가 주문 실패 ({symbol}, {side}, {amount}, {price}): {e}")
            raise

    async def cancel_order(self, symbol: str, order_id: str) -> bool:
        """주문 취소"""
        try:
            if not self.is_connected:
                raise Exception("거래소가 연결되지 않았습니다")

            await self.exchange.cancel_order(order_id, symbol)
            logger.info(f"주문 취소 성공: {order_id}")
            return True

        except Exception as e:
            logger.error(f"주문 취소 실패 ({order_id}): {e}")
            return False

    async def get_order_status(self, symbol: str, order_id: str) -> OrderResponse:
        """주문 상태 조회"""
        try:
            if not self.is_connected:
                raise Exception("거래소가 연결되지 않았습니다")

            order = await self.exchange.fetch_order(order_id, symbol)

            return OrderResponse(
                order_id=order['id'],
                symbol=symbol,
                side=OrderSide(order['side']),
                amount=Decimal(str(order.get('cost', 0))),
                price=Decimal(str(order.get('price', 0))) if order.get('price') else None,
                status=self._convert_order_status(order['status']),
                timestamp=datetime.fromtimestamp(order['timestamp'] / 1000),
                filled_amount=Decimal(str(order.get('filled', 0))),
                fee=Decimal(str(order.get('fee', {}).get('cost', 0)))
            )

        except Exception as e:
            logger.error(f"주문 상태 조회 실패 ({order_id}): {e}")
            raise

    async def get_ohlcv(self, symbol: str, timeframe: str = '1m',
                        limit: int = 100) -> List[List]:
        """OHLCV 데이터 조회"""
        try:
            if not self.is_connected:
                raise Exception("거래소가 연결되지 않았습니다")

            ohlcv = await self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
            return ohlcv

        except Exception as e:
            logger.error(f"OHLCV 데이터 조회 실패 ({symbol}): {e}")
            raise

    def _convert_order_status(self, ccxt_status: str) -> OrderStatus:
        """CCXT 주문 상태를 내부 상태로 변환"""
        status_mapping = {
            'open': OrderStatus.PENDING,
            'closed': OrderStatus.FILLED,
            'canceled': OrderStatus.CANCELLED,
            'cancelled': OrderStatus.CANCELLED,
            'partial': OrderStatus.PARTIAL,
            'rejected': OrderStatus.FAILED,
            'expired': OrderStatus.FAILED
        }
        return status_mapping.get(ccxt_status, OrderStatus.PENDING)

    async def health_check(self) -> Dict[str, Any]:
        """거래소 연결 상태 확인"""
        try:
            if not self.exchange:
                return {"status": "disconnected", "error": "Exchange not initialized"}

            # 간단한 API 호출로 연결 확인
            await self.exchange.fetch_markets()

            return {
                "status": "connected",
                "sandbox": settings.UPBIT_SANDBOX,
                "timestamp": datetime.now().isoformat(),
                "rate_limit": self.exchange.rateLimit
            }

        except Exception as e:
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.now().isoformat()
            }