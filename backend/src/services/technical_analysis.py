"""
기술적 분석 서비스
"""
import numpy as np
import pandas as pd
import talib
from typing import List, Dict, Tuple, Optional
from decimal import Decimal
from datetime import datetime
from loguru import logger

from ..models.trading import TechnicalIndicators, MarketData
from ..core.config import settings


class TechnicalAnalysisService:
    """기술적 분석 서비스 클래스"""

    def __init__(self):
        self.cache: Dict[str, Dict] = {}
        self.cache_ttl = 60  # 60초 캐시

    def calculate_rsi(self, prices: List[float], period: int = None) -> float:
        """RSI (Relative Strength Index) 계산"""
        try:
            period = period or settings.RSI_PERIOD
            prices_array = np.array(prices, dtype=float)

            if len(prices_array) < period + 1:
                return 50.0  # 기본값

            rsi = talib.RSI(prices_array, timeperiod=period)
            return float(rsi[-1]) if not np.isnan(rsi[-1]) else 50.0

        except Exception as e:
            logger.error(f"RSI 계산 실패: {e}")
            return 50.0

    def calculate_macd(self, prices: List[float], fast: int = None, slow: int = None,
                      signal: int = None) -> Tuple[float, float, float]:
        """MACD 계산"""
        try:
            fast = fast or settings.MACD_FAST
            slow = slow or settings.MACD_SLOW
            signal = signal or settings.MACD_SIGNAL

            prices_array = np.array(prices, dtype=float)

            if len(prices_array) < slow + signal:
                return 0.0, 0.0, 0.0

            macd_line, macd_signal, macd_histogram = talib.MACD(
                prices_array, fastperiod=fast, slowperiod=slow, signalperiod=signal
            )

            macd = float(macd_line[-1]) if not np.isnan(macd_line[-1]) else 0.0
            signal_val = float(macd_signal[-1]) if not np.isnan(macd_signal[-1]) else 0.0
            histogram = float(macd_histogram[-1]) if not np.isnan(macd_histogram[-1]) else 0.0

            return macd, signal_val, histogram

        except Exception as e:
            logger.error(f"MACD 계산 실패: {e}")
            return 0.0, 0.0, 0.0

    def calculate_bollinger_bands(self, prices: List[float], period: int = None,
                                 std: float = None) -> Tuple[float, float, float]:
        """볼린저 밴드 계산"""
        try:
            period = period or settings.BB_PERIOD
            std = std or settings.BB_STD

            prices_array = np.array(prices, dtype=float)

            if len(prices_array) < period:
                last_price = prices_array[-1] if len(prices_array) > 0 else 0.0
                return last_price * 1.02, last_price, last_price * 0.98

            upper, middle, lower = talib.BBANDS(
                prices_array, timeperiod=period, nbdevup=std, nbdevdn=std
            )

            upper_val = float(upper[-1]) if not np.isnan(upper[-1]) else prices_array[-1] * 1.02
            middle_val = float(middle[-1]) if not np.isnan(middle[-1]) else prices_array[-1]
            lower_val = float(lower[-1]) if not np.isnan(lower[-1]) else prices_array[-1] * 0.98

            return upper_val, middle_val, lower_val

        except Exception as e:
            logger.error(f"볼린저 밴드 계산 실패: {e}")
            last_price = prices[-1] if prices else 0.0
            return last_price * 1.02, last_price, last_price * 0.98

    def calculate_sma(self, prices: List[float], period: int) -> float:
        """단순 이동평균 계산"""
        try:
            prices_array = np.array(prices, dtype=float)

            if len(prices_array) < period:
                return float(np.mean(prices_array))

            sma = talib.SMA(prices_array, timeperiod=period)
            return float(sma[-1]) if not np.isnan(sma[-1]) else float(np.mean(prices_array))

        except Exception as e:
            logger.error(f"SMA 계산 실패: {e}")
            return float(np.mean(prices)) if prices else 0.0

    def calculate_ema(self, prices: List[float], period: int) -> float:
        """지수 이동평균 계산"""
        try:
            prices_array = np.array(prices, dtype=float)

            if len(prices_array) < period:
                return float(np.mean(prices_array))

            ema = talib.EMA(prices_array, timeperiod=period)
            return float(ema[-1]) if not np.isnan(ema[-1]) else float(np.mean(prices_array))

        except Exception as e:
            logger.error(f"EMA 계산 실패: {e}")
            return float(np.mean(prices)) if prices else 0.0

    def calculate_stochastic(self, highs: List[float], lows: List[float],
                           closes: List[float], k_period: int = 14,
                           d_period: int = 3) -> Tuple[float, float]:
        """스토캐스틱 계산"""
        try:
            high_array = np.array(highs, dtype=float)
            low_array = np.array(lows, dtype=float)
            close_array = np.array(closes, dtype=float)

            if len(close_array) < k_period:
                return 50.0, 50.0

            slowk, slowd = talib.STOCH(
                high_array, low_array, close_array,
                fastk_period=k_period, slowk_period=3, slowk_matype=0,
                slowd_period=d_period, slowd_matype=0
            )

            k = float(slowk[-1]) if not np.isnan(slowk[-1]) else 50.0
            d = float(slowd[-1]) if not np.isnan(slowd[-1]) else 50.0

            return k, d

        except Exception as e:
            logger.error(f"스토캐스틱 계산 실패: {e}")
            return 50.0, 50.0

    def calculate_williams_r(self, highs: List[float], lows: List[float],
                            closes: List[float], period: int = 14) -> float:
        """윌리엄스 %R 계산"""
        try:
            high_array = np.array(highs, dtype=float)
            low_array = np.array(lows, dtype=float)
            close_array = np.array(closes, dtype=float)

            if len(close_array) < period:
                return -50.0

            willr = talib.WILLR(high_array, low_array, close_array, timeperiod=period)
            return float(willr[-1]) if not np.isnan(willr[-1]) else -50.0

        except Exception as e:
            logger.error(f"윌리엄스 %R 계산 실패: {e}")
            return -50.0

    def calculate_all_indicators(self, ohlcv_data: List[List]) -> TechnicalIndicators:
        """모든 기술적 지표 계산"""
        try:
            if len(ohlcv_data) < 50:  # 최소 데이터 요구량
                raise ValueError("기술적 지표 계산을 위한 충분한 데이터가 없습니다")

            # OHLCV 데이터 분리
            timestamps = [row[0] for row in ohlcv_data]
            opens = [float(row[1]) for row in ohlcv_data]
            highs = [float(row[2]) for row in ohlcv_data]
            lows = [float(row[3]) for row in ohlcv_data]
            closes = [float(row[4]) for row in ohlcv_data]
            volumes = [float(row[5]) for row in ohlcv_data]

            # 각 지표 계산
            rsi = self.calculate_rsi(closes)
            macd, macd_signal, _ = self.calculate_macd(closes)
            bb_upper, bb_middle, bb_lower = self.calculate_bollinger_bands(closes)
            sma_20 = self.calculate_sma(closes, settings.SMA_SHORT)
            sma_50 = self.calculate_sma(closes, settings.SMA_LONG)

            return TechnicalIndicators(
                symbol="",  # 호출자에서 설정
                rsi=rsi,
                macd=macd,
                macd_signal=macd_signal,
                bb_upper=Decimal(str(bb_upper)),
                bb_middle=Decimal(str(bb_middle)),
                bb_lower=Decimal(str(bb_lower)),
                sma_20=Decimal(str(sma_20)),
                sma_50=Decimal(str(sma_50)),
                timestamp=datetime.now()
            )

        except Exception as e:
            logger.error(f"기술적 지표 계산 실패: {e}")
            raise

    def generate_trading_signal(self, indicators: TechnicalIndicators,
                               current_price: Decimal) -> Dict[str, any]:
        """기술적 지표를 바탕으로 거래 신호 생성"""
        try:
            signals = {}
            score = 0  # 종합 점수 (-100 ~ +100)
            confidence = 0.0

            # RSI 신호
            if indicators.rsi < settings.RSI_OVERSOLD:
                signals['rsi'] = 'buy'
                score += 20
            elif indicators.rsi > settings.RSI_OVERBOUGHT:
                signals['rsi'] = 'sell'
                score -= 20
            else:
                signals['rsi'] = 'neutral'

            # MACD 신호
            if indicators.macd > indicators.macd_signal:
                signals['macd'] = 'buy'
                score += 15
            else:
                signals['macd'] = 'sell'
                score -= 15

            # 볼린저 밴드 신호
            price_float = float(current_price)
            if price_float <= float(indicators.bb_lower):
                signals['bollinger'] = 'buy'
                score += 25
            elif price_float >= float(indicators.bb_upper):
                signals['bollinger'] = 'sell'
                score -= 25
            else:
                signals['bollinger'] = 'neutral'

            # 이동평균 신호
            if indicators.sma_20 > indicators.sma_50:
                signals['sma'] = 'buy'
                score += 10
            else:
                signals['sma'] = 'sell'
                score -= 10

            # 종합 판단
            if score >= 30:
                recommendation = 'buy'
                confidence = min(abs(score) / 70.0, 1.0)
            elif score <= -30:
                recommendation = 'sell'
                confidence = min(abs(score) / 70.0, 1.0)
            else:
                recommendation = 'hold'
                confidence = 0.3

            return {
                'recommendation': recommendation,
                'confidence': confidence,
                'score': score,
                'signals': signals,
                'indicators': {
                    'rsi': indicators.rsi,
                    'macd': indicators.macd,
                    'macd_signal': indicators.macd_signal,
                    'bb_upper': float(indicators.bb_upper),
                    'bb_middle': float(indicators.bb_middle),
                    'bb_lower': float(indicators.bb_lower),
                    'sma_20': float(indicators.sma_20),
                    'sma_50': float(indicators.sma_50)
                }
            }

        except Exception as e:
            logger.error(f"거래 신호 생성 실패: {e}")
            return {
                'recommendation': 'hold',
                'confidence': 0.0,
                'score': 0,
                'signals': {},
                'indicators': {}
            }

    def is_oversold(self, rsi: float) -> bool:
        """과매도 상태 확인"""
        return rsi < settings.RSI_OVERSOLD

    def is_overbought(self, rsi: float) -> bool:
        """과매수 상태 확인"""
        return rsi > settings.RSI_OVERBOUGHT

    def is_bullish_divergence(self, prices: List[float], rsi_values: List[float]) -> bool:
        """상승 다이버전스 확인"""
        try:
            if len(prices) < 10 or len(rsi_values) < 10:
                return False

            # 최근 10개 데이터로 판단
            recent_prices = prices[-10:]
            recent_rsi = rsi_values[-10:]

            # 가격은 하락하지만 RSI는 상승하는 패턴 확인
            price_trend = np.polyfit(range(len(recent_prices)), recent_prices, 1)[0]
            rsi_trend = np.polyfit(range(len(recent_rsi)), recent_rsi, 1)[0]

            return price_trend < 0 and rsi_trend > 0

        except Exception:
            return False

    def is_bearish_divergence(self, prices: List[float], rsi_values: List[float]) -> bool:
        """하락 다이버전스 확인"""
        try:
            if len(prices) < 10 or len(rsi_values) < 10:
                return False

            recent_prices = prices[-10:]
            recent_rsi = rsi_values[-10:]

            price_trend = np.polyfit(range(len(recent_prices)), recent_prices, 1)[0]
            rsi_trend = np.polyfit(range(len(recent_rsi)), recent_rsi, 1)[0]

            return price_trend > 0 and rsi_trend < 0

        except Exception:
            return False