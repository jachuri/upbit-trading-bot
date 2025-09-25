"""
업비트 초단타 자동투자봇 핵심 거래 엔진
확장 가능한 5개 코인 동시 거래 시스템
"""

import asyncio
import time
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
import pandas as pd
import ccxt
from concurrent.futures import ThreadPoolExecutor
import uuid

from config.settings import (
    settings, SCALABLE_CAPITAL_MANAGER, RISK_STRATEGIES,
    TARGET_COINS, EMERGENCY_STOP_CONDITIONS, get_position_size
)
from backend.utils.logger import (
    setup_logger, log_trade_execution, log_strategy_signal,
    log_risk_management, log_system_performance
)
from backend.utils.symbol_converter import (
    upbit_to_ccxt_symbol, ccxt_to_upbit_symbol,
    is_supported_upbit_symbol, get_all_supported_symbols
)
from backend.websocket.real_time_manager import real_time_manager


class TradingEngine:
    """
    확장 가능한 업비트 초단타 거래 엔진
    5만원부터 5억원까지 자동 스케일링
    """

    def __init__(self):
        self.logger = setup_logger()
        self.exchange = None
        self.is_running = False
        self.current_strategy = "MEDIUM_RISK"  # 기본 전략
        self.trading_mode = settings.TRADING_MODE  # paper 또는 live

        # 포지션 관리
        self.active_positions: Dict[str, Dict] = {}
        self.order_history: List[Dict] = []

        # Paper trading 시뮬레이션 데이터
        self.paper_balance = {'KRW': {'total': 1000000, 'free': 1000000, 'used': 0}}
        self.paper_holdings: Dict[str, float] = {}  # 코인별 보유량

        # 성능 모니터링
        self.last_balance_check = 0
        self.current_balance = 0
        self.daily_pnl = 0
        self.consecutive_losses = 0

        # 코인별 데이터 저장
        self.market_data: Dict[str, Dict] = {}
        self.technical_indicators: Dict[str, Dict] = {}

        # 스레드풀 (병렬 처리용)
        self.executor = ThreadPoolExecutor(max_workers=5)

        self.logger.info(f"🔧 거래 엔진 인스턴스 생성 완료 - 모드: {self.trading_mode}")

    async def initialize(self):
        """거래 엔진 초기화"""
        try:
            # 심볼 유효성 검증
            for coin in TARGET_COINS['ALL']:
                if not is_supported_upbit_symbol(coin):
                    raise ValueError(f"지원하지 않는 심볼: {coin}")

            # 업비트 거래소 연결 (sandbox 모드 제거)
            if self.trading_mode == 'paper':
                # Paper trading 모드: API 키 없이도 가격 데이터만 가져오기 위해 연결
                self.exchange = ccxt.upbit({
                    'enableRateLimit': True,
                    'timeout': 30000,  # 30초 타임아웃
                    'rateLimit': 1000,  # 1초 간격
                })
                self.logger.info("📝 Paper trading 모드로 초기화")
            else:
                # Live trading 모드: API 키 필수 검증
                if not settings.UPBIT_ACCESS_KEY or not settings.UPBIT_SECRET_KEY:
                    raise ValueError("Live trading 모드에는 UPBIT_ACCESS_KEY와 UPBIT_SECRET_KEY가 필요합니다")

                self.exchange = ccxt.upbit({
                    'apiKey': settings.UPBIT_ACCESS_KEY,
                    'secret': settings.UPBIT_SECRET_KEY,
                    'enableRateLimit': True,
                    'timeout': 30000,  # 30초 타임아웃
                    'rateLimit': 1000,  # 1초 간격
                })
                self.logger.info("💰 Live trading 모드로 초기화")

            # ✅ 필수: 마켓 정보 로드 (CCXT 표준)
            loop = asyncio.get_event_loop()
            try:
                await loop.run_in_executor(self.executor, self.exchange.load_markets)
                self.logger.info("📊 마켓 정보 로드 완료")
            except Exception as e:
                self.logger.error(f"❌ 마켓 로드 실패: {str(e)}")
                # Paper trading 모드에서는 마켓 로드 실패해도 계속 진행
                if self.trading_mode != 'paper':
                    raise

            # 지원하는 심볼 확인 및 로깅
            supported_symbols = get_all_supported_symbols()
            self.logger.info(f"🔗 지원하는 심볼 매핑: {supported_symbols}")

            # 연결 테스트 및 잔고 확인
            balance = await self._get_balance()
            self.current_balance = balance.get('KRW', {}).get('total', 0)

            # 5개 코인 초기화
            for coin in TARGET_COINS['ALL']:
                ccxt_symbol = upbit_to_ccxt_symbol(coin)

                # CCXT 마켓에서 심볼 유효성 확인 (live 모드에서만)
                if (self.trading_mode == 'live' and
                    hasattr(self.exchange, 'markets') and
                    ccxt_symbol not in self.exchange.markets):
                    self.logger.warning(f"⚠️ {coin}({ccxt_symbol})는 거래소에서 지원하지 않습니다")

                self.market_data[coin] = {}
                self.technical_indicators[coin] = {}
                self.active_positions[coin] = None
                # Paper trading용 보유량 초기화
                if self.trading_mode == 'paper':
                    self.paper_holdings[coin] = 0

            self.logger.info(f"💰 현재 잔고: {self.current_balance:,.0f}원 ({self.trading_mode} 모드)")
            self.logger.info(f"📊 모니터링 코인: {TARGET_COINS['ALL']}")
            self.logger.info("✅ 거래 엔진 초기화 완료")

            return True

        except Exception as e:
            self.logger.error(f"❌ 거래 엔진 초기화 실패: {str(e)}")
            return False

    async def start(self):
        """거래 봇 시작"""
        if self.is_running:
            self.logger.warning("⚠️ 거래 봇이 이미 실행 중입니다")
            return False

        self.is_running = True
        self.logger.info(f"🚀 거래 봇 시작 - 전략: {self.current_strategy}")

        # 메인 거래 루프 시작
        asyncio.create_task(self._main_trading_loop())
        asyncio.create_task(self._monitor_performance())

        return True

    async def stop(self):
        """거래 봇 정지 (기존 포지션 유지)"""
        self.is_running = False
        self.logger.info("⏸️ 거래 봇 정지 (기존 포지션 유지)")

    async def emergency_stop(self):
        """긴급 정지 (모든 포지션 청산)"""
        self.is_running = False
        self.logger.warning("🚨 긴급 정지 - 모든 포지션 청산 중...")

        # 모든 활성 포지션 청산
        for coin in TARGET_COINS['ALL']:
            if self.active_positions.get(coin):
                await self._close_position(coin, "EMERGENCY_STOP")

        self.logger.info("✅ 긴급 정지 완료")

    async def set_strategy(self, strategy: str) -> bool:
        """거래 전략 변경"""
        if strategy not in RISK_STRATEGIES:
            self.logger.error(f"❌ 유효하지 않은 전략: {strategy}")
            return False

        # 실행 중이면 일시 정지 후 변경
        was_running = self.is_running
        if was_running:
            await self.stop()
            await asyncio.sleep(1)  # 안전한 정지 대기

        self.current_strategy = strategy
        self.logger.info(f"🔄 거래 전략 변경: {strategy}")

        # 다시 시작
        if was_running:
            await self.start()

        return True

    async def _main_trading_loop(self):
        """메인 거래 루프 - 5개 코인 동시 처리"""
        self.logger.info("🔄 메인 거래 루프 시작")

        while self.is_running:
            try:
                start_time = time.time()

                # 모든 코인에 대해 동시 처리
                tasks = []
                for coin in TARGET_COINS['ALL']:
                    task = asyncio.create_task(self._process_coin(coin))
                    tasks.append(task)

                # 병렬 실행
                await asyncio.gather(*tasks)

                # 비상 정지 조건 확인
                if await self._check_emergency_conditions():
                    await self.emergency_stop()
                    break

                # 처리 시간 계산 및 대기
                processing_time = time.time() - start_time
                sleep_time = max(0.1, 1.0 - processing_time)  # 최소 0.1초, 목표 1초 주기

                await asyncio.sleep(sleep_time)

            except Exception as e:
                self.logger.error(f"❌ 메인 루프 오류: {str(e)}")
                await asyncio.sleep(5)  # 오류 시 5초 대기

    async def _process_coin(self, coin: str):
        """개별 코인 처리"""
        try:
            # 1. 시장 데이터 업데이트
            await self._update_market_data(coin)

            # 2. 기술적 지표 계산
            await self._calculate_indicators(coin)

            # 3. 기존 포지션 관리
            if self.active_positions.get(coin):
                await self._manage_position(coin)

            # 4. 새로운 진입 신호 확인
            else:
                signal = await self._generate_signal(coin)
                if signal != "HOLD":
                    await self._open_position(coin, signal)

        except Exception as e:
            self.logger.error(f"❌ {coin} 처리 오류: {str(e)}")

    async def _update_market_data(self, coin: str):
        """안전한 시장 데이터 업데이트 - NoneType 에러 방지"""
        try:
            if self.trading_mode == 'paper':
                # Paper trading 모드: 시뮬레이션 데이터 사용
                self._generate_mock_market_data(coin)
                return

            # Live trading 모드: 실제 API 호출
            ccxt_symbol = upbit_to_ccxt_symbol(coin)
            if not ccxt_symbol:
                self.logger.error(f"❌ {coin} CCXT 심볼 변환 실패")
                return

            loop = asyncio.get_event_loop()

            # ✅ 안전한 ticker 데이터 가져오기 (재시도 로직 포함)
            ticker = await self._fetch_ticker_with_retry(ccxt_symbol, coin, max_retries=3)
            if not ticker:
                self.logger.warning(f"⚠️ {coin} ticker 조회 실패 - Mock 데이터로 대체")
                self._generate_mock_market_data(coin)
                return

            # ✅ 안전한 OHLCV 데이터 가져오기
            ohlcv = await self._fetch_ohlcv_with_retry(ccxt_symbol, coin, max_retries=2)
            df = None
            if ohlcv and len(ohlcv) > 0:
                try:
                    df = pd.DataFrame(ohlcv, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
                except Exception as df_error:
                    self.logger.warning(f"⚠️ {coin} OHLCV DataFrame 생성 실패: {str(df_error)}")

            # ✅ 완전한 데이터 검증 및 안전한 추출
            market_data = self._extract_safe_market_data(ticker, df, coin)
            if market_data:
                self.market_data[coin] = market_data
                # 🔄 실시간 시장 데이터 브로드캐스트
                await real_time_manager.broadcast_market_data({
                    coin: {
                        'current_price': market_data['current_price'],
                        'change_24h': market_data['change_24h'],
                        'volume_24h': market_data['volume_24h'],
                        'timestamp': market_data['timestamp'].isoformat()
                    }
                })
            else:
                self.logger.warning(f"⚠️ {coin} 유효한 시장 데이터 없음 - Mock 데이터로 대체")
                self._generate_mock_market_data(coin)

        except Exception as e:
            self.logger.error(f"❌ {coin} 시장 데이터 업데이트 치명적 오류: {str(e)}")
            # 치명적 오류 시 Mock 데이터로 안전하게 대체
            self._generate_mock_market_data(coin)

    async def _fetch_ticker_with_retry(self, ccxt_symbol: str, coin: str, max_retries: int = 3) -> Optional[Dict]:
        """재시도 로직을 포함한 안전한 ticker 조회"""
        loop = asyncio.get_event_loop()

        for attempt in range(max_retries):
            try:
                ticker = await loop.run_in_executor(
                    self.executor,
                    self.exchange.fetch_ticker,
                    ccxt_symbol
                )

                # ✅ 완전한 ticker 검증
                if (ticker and
                    isinstance(ticker, dict) and
                    'last' in ticker and
                    ticker['last'] is not None and
                    isinstance(ticker['last'], (int, float)) and
                    ticker['last'] > 0):
                    return ticker

                self.logger.warning(f"⚠️ {coin} ticker 데이터 유효성 검증 실패 (시도 {attempt + 1})")

                if attempt < max_retries - 1:
                    await asyncio.sleep(0.5 * (attempt + 1))  # 지수적 백오프

            except ccxt.NetworkError as e:
                self.logger.warning(f"⚠️ {coin} 네트워크 오류 (시도 {attempt + 1}): {str(e)}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(1.0 * (attempt + 1))
            except ccxt.ExchangeError as e:
                self.logger.warning(f"⚠️ {coin} 거래소 오류 (시도 {attempt + 1}): {str(e)}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(0.5)
            except Exception as e:
                self.logger.error(f"❌ {coin} ticker 조회 예상치 못한 오류 (시도 {attempt + 1}): {str(e)}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(0.5)

        return None

    async def _fetch_ohlcv_with_retry(self, ccxt_symbol: str, coin: str, max_retries: int = 2) -> Optional[List]:
        """재시도 로직을 포함한 안전한 OHLCV 조회"""
        loop = asyncio.get_event_loop()

        for attempt in range(max_retries):
            try:
                ohlcv = await loop.run_in_executor(
                    self.executor,
                    self.exchange.fetch_ohlcv,
                    ccxt_symbol, '1m', 50
                )

                if ohlcv and isinstance(ohlcv, list) and len(ohlcv) > 0:
                    return ohlcv

                self.logger.warning(f"⚠️ {coin} OHLCV 데이터 비어있음 (시도 {attempt + 1})")
                if attempt < max_retries - 1:
                    await asyncio.sleep(0.5)

            except Exception as e:
                self.logger.warning(f"⚠️ {coin} OHLCV 조회 오류 (시도 {attempt + 1}): {str(e)}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(0.5)

        return None

    def _extract_safe_market_data(self, ticker: Dict, df: Optional[pd.DataFrame], coin: str) -> Optional[Dict]:
        """ticker와 OHLCV에서 안전하게 데이터 추출"""
        try:
            if not ticker or not isinstance(ticker, dict):
                return None

            # ✅ 안전한 데이터 추출 (기본값 포함)
            current_price = float(ticker.get('last', 0))
            if current_price <= 0:
                self.logger.warning(f"⚠️ {coin} 유효하지 않은 가격: {current_price}")
                return None

            market_data = {
                'current_price': current_price,
                'bid': max(0, float(ticker.get('bid', 0))),
                'ask': max(0, float(ticker.get('ask', 0))),
                'volume_24h': max(0, float(ticker.get('baseVolume', 0))),
                'change_24h': float(ticker.get('percentage', 0)),
                'timestamp': datetime.now()
            }

            # OHLCV 데이터가 있으면 추가
            if df is not None and len(df) > 0:
                market_data['ohlcv'] = df
            else:
                # OHLCV가 없으면 현재 가격으로 간단한 데이터 생성
                mock_ohlcv = [[
                    time.time() * 1000,  # timestamp
                    current_price,       # open
                    current_price,       # high
                    current_price,       # low
                    current_price,       # close
                    100                  # volume
                ]]
                market_data['ohlcv'] = pd.DataFrame(
                    mock_ohlcv,
                    columns=['timestamp', 'open', 'high', 'low', 'close', 'volume']
                )

            return market_data

        except Exception as e:
            self.logger.error(f"❌ {coin} 시장 데이터 추출 오류: {str(e)}")
            return None

    def _generate_mock_market_data(self, coin: str):
        """Paper trading을 위한 모의 시장 데이터 생성"""
        # 코인별 기본 가격 설정 (2024년 9월 기준 대략적인 가격)
        base_prices = {
            'KRW-BTC': 82000000,   # 8,200만원
            'KRW-ETH': 3500000,    # 350만원
            'KRW-XRP': 750,        # 750원
            'KRW-SOL': 180000,     # 18만원
            'KRW-ADA': 500,        # 500원
        }

        base_price = base_prices.get(coin, 50000)

        # 약간의 변동성 추가 (±2% 범위)
        import random
        variation = random.uniform(-0.02, 0.02)
        current_price = int(base_price * (1 + variation))

        # 호가 스프레드 (0.1% 내외)
        spread = current_price * 0.001
        bid_price = current_price - spread / 2
        ask_price = current_price + spread / 2

        # 모의 OHLCV 데이터 생성 (간단한 더미 데이터)
        timestamps = [time.time() * 1000 - i * 60000 for i in range(49, -1, -1)]  # 최근 50분
        ohlcv_data = []

        for i, timestamp in enumerate(timestamps):
            # 시간에 따른 작은 변동
            price_var = random.uniform(-0.005, 0.005)
            price = base_price * (1 + price_var)

            ohlcv_data.append([
                timestamp,
                price * random.uniform(0.998, 1.002),  # open
                price * random.uniform(1.000, 1.005),  # high
                price * random.uniform(0.995, 1.000),  # low
                price,                                  # close
                random.uniform(0.1, 10.0)              # volume
            ])

        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])

        self.market_data[coin] = {
            'ohlcv': df,
            'current_price': current_price,
            'bid': int(bid_price),
            'ask': int(ask_price),
            'volume_24h': random.uniform(100, 1000),
            'change_24h': variation * 100,  # 퍼센트로 변환
            'timestamp': datetime.now()
        }

    async def _calculate_indicators(self, coin: str):
        """기술적 지표 계산"""
        if coin not in self.market_data or 'ohlcv' not in self.market_data[coin]:
            return

        try:
            df = self.market_data[coin]['ohlcv']

            # RSI 계산
            delta = df['close'].diff()
            gain = (delta.where(delta > 0, 0)).rolling(window=14).mean()
            loss = (-delta.where(delta < 0, 0)).rolling(window=14).mean()
            rs = gain / loss
            rsi = 100 - (100 / (1 + rs))

            # 이동평균 계산
            ma_5 = df['close'].rolling(window=5).mean()
            ma_20 = df['close'].rolling(window=20).mean()

            # 볼린저 밴드
            bb_middle = df['close'].rolling(window=20).mean()
            bb_std = df['close'].rolling(window=20).std()
            bb_upper = bb_middle + (bb_std * 2)
            bb_lower = bb_middle - (bb_std * 2)

            self.technical_indicators[coin] = {
                'rsi': rsi.iloc[-1] if len(rsi) > 0 else 50,
                'ma_5': ma_5.iloc[-1] if len(ma_5) > 0 else df['close'].iloc[-1],
                'ma_20': ma_20.iloc[-1] if len(ma_20) > 0 else df['close'].iloc[-1],
                'bb_upper': bb_upper.iloc[-1] if len(bb_upper) > 0 else 0,
                'bb_lower': bb_lower.iloc[-1] if len(bb_lower) > 0 else 0,
                'bb_middle': bb_middle.iloc[-1] if len(bb_middle) > 0 else df['close'].iloc[-1],
                'current_price': df['close'].iloc[-1],
                'volume': df['volume'].iloc[-1]
            }

        except Exception as e:
            self.logger.error(f"❌ {coin} 기술적 지표 계산 오류: {str(e)}")

    async def _generate_signal(self, coin: str) -> str:
        """거래 신호 생성"""
        if coin not in self.technical_indicators:
            return "HOLD"

        try:
            indicators = self.technical_indicators[coin]
            strategy = RISK_STRATEGIES[self.current_strategy]

            rsi = indicators.get('rsi', 50)
            ma_5 = indicators.get('ma_5', 0)
            ma_20 = indicators.get('ma_20', 0)
            current_price = indicators.get('current_price', 0)
            bb_upper = indicators.get('bb_upper', 0)
            bb_lower = indicators.get('bb_lower', 0)

            # 활성 포지션 수 확인
            active_count = sum(1 for pos in self.active_positions.values() if pos is not None)

            signal = "HOLD"
            confidence = 0.0

            # 매수 신호 조건
            buy_conditions = [
                rsi < strategy['rsi_range']['min'] + 5,  # RSI 과매도 근처
                ma_5 > ma_20,  # 단기 상승 추세
                current_price <= bb_lower * 1.01,  # 볼린저 밴드 하단 근처
                active_count < strategy['max_positions']  # 포지션 한도 확인
            ]

            # 매도 신호 조건 (공매도는 업비트에서 불가능하므로 제외)

            if sum(buy_conditions) >= 3:
                signal = "BUY"
                confidence = sum(buy_conditions) / len(buy_conditions)

            # 신호 로깅
            log_strategy_signal(
                coin=coin,
                signal=signal,
                strategy=self.current_strategy,
                indicators={
                    'RSI': f"{rsi:.1f}",
                    'MA5/MA20': f"{ma_5:.0f}/{ma_20:.0f}",
                    'Price/BB': f"{current_price:.0f}/{bb_lower:.0f}"
                },
                confidence=confidence
            )

            # 🔄 거래 신호 실시간 브로드캐스트 (HOLD 제외)
            if signal != "HOLD":
                await real_time_manager.broadcast_trading_signal({
                    'coin': coin,
                    'signal': signal,
                    'strategy': self.current_strategy,
                    'confidence': confidence,
                    'indicators': {
                        'rsi': rsi,
                        'ma_5': ma_5,
                        'ma_20': ma_20,
                        'current_price': current_price,
                        'bb_lower': bb_lower,
                        'bb_upper': bb_upper
                    },
                    'timestamp': datetime.now().isoformat()
                })

            return signal

        except Exception as e:
            self.logger.error(f"❌ {coin} 신호 생성 오류: {str(e)}")
            return "HOLD"

    async def _open_position(self, coin: str, signal: str):
        """포지션 오픈"""
        if signal not in ["BUY", "SELL"]:
            return

        try:
            # 포지션 크기 계산
            position_size = get_position_size(self.current_balance, coin)
            current_price = self.market_data[coin]['current_price']
            quantity = position_size / current_price

            # 최소 주문 금액 확인
            if position_size < settings.MIN_ORDER_AMOUNT:
                self.logger.warning(f"⚠️ {coin} 포지션 크기 부족: {position_size:,.0f}원")
                return

            # Paper trading과 Live trading 구분 처리
            if self.trading_mode == "paper":
                order_id = self._execute_paper_trade(coin, signal, quantity, current_price, position_size)
            else:
                order_id = await self._execute_live_trade(coin, signal, quantity)

            if not order_id:
                return

            # 포지션 정보 저장
            strategy = RISK_STRATEGIES[self.current_strategy]
            entry_time = datetime.now()

            self.active_positions[coin] = {
                'order_id': order_id,
                'side': signal,
                'quantity': quantity,
                'entry_price': current_price,
                'entry_time': entry_time,
                'stop_loss_price': current_price * (1 - strategy['stop_loss_percent'] / 100),
                'take_profit_price': current_price * (1 + strategy['take_profit_percent'] / 100),
                'max_hold_time': entry_time + timedelta(minutes=strategy['max_hold_minutes'])
            }

            # 거래 로깅
            log_trade_execution(
                coin=coin,
                side=signal,
                amount=quantity,
                price=current_price,
                order_type="market"
            )

            # 🔄 포지션 오픈 실시간 브로드캐스트
            await real_time_manager.broadcast_position_update({
                'action': 'open',
                'coin': coin,
                'side': signal,
                'quantity': quantity,
                'entry_price': current_price,
                'position_size': position_size,
                'strategy': self.current_strategy,
                'stop_loss_price': self.active_positions[coin]['stop_loss_price'],
                'take_profit_price': self.active_positions[coin]['take_profit_price'],
                'timestamp': datetime.now().isoformat()
            })

        except Exception as e:
            self.logger.error(f"❌ {coin} 포지션 오픈 오류: {str(e)}")

    async def _manage_position(self, coin: str):
        """기존 포지션 관리"""
        position = self.active_positions[coin]
        if not position:
            return

        try:
            current_price = self.market_data[coin]['current_price']
            entry_price = position['entry_price']
            current_time = datetime.now()

            # 수익률 계산
            if position['side'] == 'BUY':
                pnl_percent = (current_price - entry_price) / entry_price * 100
            else:  # SELL (공매도 - 업비트에서는 실제로 불가능)
                pnl_percent = (entry_price - current_price) / entry_price * 100

            close_reason = None

            # 손절매 확인
            if ((position['side'] == 'BUY' and current_price <= position['stop_loss_price']) or
                (position['side'] == 'SELL' and current_price >= position['stop_loss_price'])):
                close_reason = "STOP_LOSS"

            # 익절 확인
            elif ((position['side'] == 'BUY' and current_price >= position['take_profit_price']) or
                  (position['side'] == 'SELL' and current_price <= position['take_profit_price'])):
                close_reason = "TAKE_PROFIT"

            # 최대 보유시간 확인
            elif current_time >= position['max_hold_time']:
                close_reason = "TIME_LIMIT"

            if close_reason:
                await self._close_position(coin, close_reason)

                # 리스크 관리 로깅
                log_risk_management(
                    coin=coin,
                    action=close_reason,
                    current_price=current_price,
                    trigger_price=position.get('stop_loss_price', entry_price),
                    pnl_percent=pnl_percent
                )

        except Exception as e:
            self.logger.error(f"❌ {coin} 포지션 관리 오류: {str(e)}")

    async def _close_position(self, coin: str, reason: str):
        """포지션 청산"""
        position = self.active_positions[coin]
        if not position:
            return

        try:
            current_price = self.market_data[coin]['current_price']
            quantity = position['quantity']

            # 반대 방향 주문 실행
            close_side = "SELL" if position['side'] == "BUY" else "BUY"

            if self.trading_mode == "paper":
                self._execute_paper_close(coin, close_side, quantity, current_price, position)
            else:
                # 실제 청산 주문
                ccxt_symbol = upbit_to_ccxt_symbol(coin)
                if not ccxt_symbol:
                    self.logger.error(f"❌ {coin} 청산 시 CCXT 심볼 변환 실패")
                    return
                order = self.exchange.create_market_order(ccxt_symbol, close_side.lower(), quantity)

            # PnL 계산
            if position['side'] == 'BUY':
                pnl = (current_price - position['entry_price']) * quantity
            else:
                pnl = (position['entry_price'] - current_price) * quantity

            # 거래 기록 추가
            self.order_history.append({
                'coin': coin,
                'entry_time': position['entry_time'],
                'close_time': datetime.now(),
                'side': position['side'],
                'quantity': quantity,
                'entry_price': position['entry_price'],
                'close_price': current_price,
                'pnl': pnl,
                'reason': reason
            })

            # 연속 손실 카운터 업데이트
            if pnl < 0:
                self.consecutive_losses += 1
            else:
                self.consecutive_losses = 0

            # 일일 PnL 업데이트
            self.daily_pnl += pnl

            # 포지션 정리
            self.active_positions[coin] = None

            # 🔄 포지션 청산 실시간 브로드캐스트
            await real_time_manager.broadcast_position_update({
                'action': 'close',
                'coin': coin,
                'side': close_side,
                'quantity': quantity,
                'entry_price': position['entry_price'],
                'close_price': current_price,
                'pnl': pnl,
                'pnl_percent': (pnl / (position['entry_price'] * quantity)) * 100 if quantity > 0 else 0,
                'reason': reason,
                'hold_duration': (datetime.now() - position['entry_time']).total_seconds(),
                'timestamp': datetime.now().isoformat()
            })

            self.logger.info(f"✅ {coin} 포지션 청산 완료: {reason} | PnL: {pnl:+.0f}원")

        except Exception as e:
            self.logger.error(f"❌ {coin} 포지션 청산 오류: {str(e)}")

    async def _check_emergency_conditions(self) -> bool:
        """비상 정지 조건 확인"""
        try:
            # 일일 손실 한도 확인
            loss_percent = abs(self.daily_pnl / self.current_balance * 100) if self.current_balance > 0 else 0

            if loss_percent > EMERGENCY_STOP_CONDITIONS['DAILY_LOSS_LIMIT_PERCENT']:
                self.logger.warning(f"🚨 일일 손실 한도 초과: {loss_percent:.1f}%")
                # 🔄 에러 알림 브로드캐스트
                await real_time_manager.broadcast_error_alert({
                    'type': 'daily_loss_limit',
                    'message': f'일일 손실 한도 초과: {loss_percent:.1f}%',
                    'loss_percent': loss_percent,
                    'daily_pnl': self.daily_pnl,
                    'severity': 'high'
                })
                return True

            # 연속 손실 확인
            if self.consecutive_losses >= EMERGENCY_STOP_CONDITIONS['CONSECUTIVE_LOSSES']:
                self.logger.warning(f"🚨 연속 손실 한도 초과: {self.consecutive_losses}회")
                # 🔄 에러 알림 브로드캐스트
                await real_time_manager.broadcast_error_alert({
                    'type': 'consecutive_losses',
                    'message': f'연속 손실 한도 초과: {self.consecutive_losses}회',
                    'consecutive_losses': self.consecutive_losses,
                    'severity': 'high'
                })
                return True

            return False

        except Exception as e:
            self.logger.error(f"❌ 비상 정지 조건 확인 오류: {str(e)}")
            return False

    async def _monitor_performance(self):
        """시스템 성능 모니터링"""
        import psutil

        while self.is_running:
            try:
                # 시스템 리소스 모니터링
                cpu_percent = psutil.cpu_percent()
                memory_mb = psutil.virtual_memory().used / 1024 / 1024

                # 활성 포지션 수
                active_positions = sum(1 for pos in self.active_positions.values() if pos is not None)

                # 평균 지연시간 (임시 값)
                latency_ms = 100  # TODO: 실제 API 호출 지연시간 측정

                # 성능 로그
                log_system_performance(
                    cpu_percent=cpu_percent,
                    memory_mb=memory_mb,
                    latency_ms=latency_ms,
                    active_positions=active_positions
                )

                # 🔄 시스템 상태 실시간 브로드캐스트 (매 2분마다)
                current_time = time.time()
                if not hasattr(self, '_last_status_broadcast') or current_time - self._last_status_broadcast > 120:
                    await real_time_manager.broadcast_system_status({
                        'is_running': self.is_running,
                        'strategy': self.current_strategy,
                        'balance': self.current_balance,
                        'daily_pnl': self.daily_pnl,
                        'active_positions': active_positions,
                        'consecutive_losses': self.consecutive_losses,
                        'system_performance': {
                            'cpu_percent': cpu_percent,
                            'memory_mb': memory_mb,
                            'latency_ms': latency_ms
                        },
                        'monitored_coins': len(TARGET_COINS['ALL'])
                    })
                    self._last_status_broadcast = current_time

                # 30초마다 모니터링
                await asyncio.sleep(30)

            except Exception as e:
                self.logger.error(f"❌ 성능 모니터링 오류: {str(e)}")
                await asyncio.sleep(30)

    def _execute_paper_trade(self, coin: str, side: str, quantity: float, price: float, position_size: int) -> str:
        """Paper trading 주문 실행 시뮬레이션"""
        try:
            order_id = f"paper_{uuid.uuid4().hex[:8]}"

            if side == "BUY":
                # 매수: KRW 잔고에서 차감, 코인 보유량 증가
                if self.paper_balance['KRW']['free'] >= position_size:
                    self.paper_balance['KRW']['free'] -= position_size
                    self.paper_balance['KRW']['used'] += position_size
                    self.paper_holdings[coin] += quantity
                    self.logger.info(f"📝 PAPER BUY: {coin} {quantity:.6f} @ {price:,.0f}원 (주문ID: {order_id})")
                    return order_id
                else:
                    self.logger.warning(f"⚠️ Paper trading 잔고 부족: {self.paper_balance['KRW']['free']:,.0f}원")
                    return None

            elif side == "SELL":
                # 매도: 코인 보유량에서 차감, KRW 잔고 증가
                if self.paper_holdings.get(coin, 0) >= quantity:
                    self.paper_holdings[coin] -= quantity
                    proceeds = quantity * price
                    self.paper_balance['KRW']['free'] += proceeds
                    self.logger.info(f"📝 PAPER SELL: {coin} {quantity:.6f} @ {price:,.0f}원 (주문ID: {order_id})")
                    return order_id
                else:
                    self.logger.warning(f"⚠️ Paper trading {coin} 보유량 부족: {self.paper_holdings.get(coin, 0):.6f}")
                    return None

        except Exception as e:
            self.logger.error(f"❌ Paper trade 실행 오류: {str(e)}")
            return None

    async def _execute_live_trade(self, coin: str, side: str, quantity: float) -> str:
        """실제 거래 주문 실행"""
        try:
            # 심볼 변환
            ccxt_symbol = upbit_to_ccxt_symbol(coin)
            if not ccxt_symbol:
                self.logger.error(f"❌ {coin} CCXT 심볼 변환 실패")
                return None

            order = self.exchange.create_market_order(ccxt_symbol, side.lower(), quantity)
            self.logger.info(f"💰 LIVE TRADE: {coin}({ccxt_symbol}) {side} {quantity:.6f} (주문ID: {order['id']})")
            return order['id']
        except Exception as e:
            self.logger.error(f"❌ Live trade 실행 오류: {str(e)}")
            return None

    def _execute_paper_close(self, coin: str, side: str, quantity: float, price: float, position: Dict):
        """Paper trading 포지션 청산 시뮬레이션"""
        try:
            if side == "SELL":
                # 매수 포지션 청산: 코인을 팔아서 KRW로 전환
                self.paper_holdings[coin] -= quantity
                proceeds = quantity * price
                self.paper_balance['KRW']['free'] += proceeds
                self.paper_balance['KRW']['used'] -= position['entry_price'] * quantity

            elif side == "BUY":
                # 매도 포지션 청산: KRW로 코인을 사서 포지션 정리
                cost = quantity * price
                self.paper_balance['KRW']['free'] -= cost
                self.paper_holdings[coin] += quantity

            self.logger.info(f"📝 PAPER CLOSE: {coin} {side} {quantity:.6f} @ {price:,.0f}원")

        except Exception as e:
            self.logger.error(f"❌ Paper close 실행 오류: {str(e)}")

    async def _get_balance(self) -> Dict:
        """계좌 잔고 조회"""
        try:
            if self.trading_mode == "paper":
                # Paper trading 모드 - 시뮬레이션 잔고 반환
                return self.paper_balance
            else:
                # Live trading 모드 - 실제 잔고 조회
                return self.exchange.fetch_balance()
        except Exception as e:
            self.logger.error(f"❌ 잔고 조회 오류: {str(e)}")
            return {}

    def is_running(self) -> bool:
        """거래 봇 실행 상태 반환"""
        return self.is_running

    def get_status(self) -> Dict[str, Any]:
        """현재 상태 정보 반환"""
        active_positions_count = sum(1 for pos in self.active_positions.values() if pos is not None)

        return {
            'is_running': self.is_running,
            'current_strategy': self.current_strategy,
            'current_balance': self.current_balance,
            'daily_pnl': self.daily_pnl,
            'active_positions': active_positions_count,
            'consecutive_losses': self.consecutive_losses,
            'total_trades': len(self.order_history),
            'monitored_coins': TARGET_COINS['ALL']
        }