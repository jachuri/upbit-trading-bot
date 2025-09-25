"""
기술적 분석 지표 단위 테스트

테스트 범위:
- RSI 계산 정확성
- MACD 지표 계산
- 볼린저 밴드 계산
- 이동평균선 계산
- 신호 생성 로직
"""
import pytest
import numpy as np
import pandas as pd
from unittest.mock import Mock, patch
from datetime import datetime, timedelta

class TestTechnicalAnalysis:
    """기술적 분석 지표 테스트 클래스"""

    @pytest.fixture
    def sample_price_data(self):
        """샘플 가격 데이터 생성"""
        # 100개의 가상 가격 데이터 생성 (50,000,000원 기준 ±10% 변동)
        np.random.seed(42)  # 재현 가능한 결과를 위한 시드 설정
        base_price = 50000000
        price_changes = np.random.normal(0, 0.02, 100)  # 평균 0, 표준편차 2%

        prices = [base_price]
        for change in price_changes:
            new_price = prices[-1] * (1 + change)
            prices.append(max(new_price, base_price * 0.5))  # 최소가 설정

        timestamps = [datetime.now() - timedelta(minutes=i) for i in range(101)]
        timestamps.reverse()

        return pd.DataFrame({
            'timestamp': timestamps,
            'close': prices,
            'high': [p * 1.01 for p in prices],
            'low': [p * 0.99 for p in prices],
            'volume': np.random.randint(100, 1000, 101)
        })

    @pytest.mark.unit
    def test_rsi_calculation(self, sample_price_data):
        """RSI 지표 계산 테스트"""
        # RSI 계산 함수 (구현 예정)
        # from services.technical_analysis import calculate_rsi
        # rsi_values = calculate_rsi(sample_price_data['close'], period=14)

        # 현재는 모의 계산
        def mock_calculate_rsi(prices, period=14):
            """RSI 계산 모의 함수"""
            if len(prices) < period:
                return None

            # 간단한 RSI 계산 (실제 구현과 다를 수 있음)
            deltas = np.diff(prices)
            gains = np.where(deltas > 0, deltas, 0)
            losses = np.where(deltas < 0, -deltas, 0)

            avg_gain = np.mean(gains[-period:])
            avg_loss = np.mean(losses[-period:])

            if avg_loss == 0:
                return 100

            rs = avg_gain / avg_loss
            rsi = 100 - (100 / (1 + rs))
            return rsi

        rsi_value = mock_calculate_rsi(sample_price_data['close'].values)

        # RSI는 0-100 범위여야 함
        assert 0 <= rsi_value <= 100

        # 극단적 가격 변동에 대한 테스트
        rising_prices = [100, 110, 120, 130, 140, 150, 160, 170, 180, 190, 200] * 2
        rsi_rising = mock_calculate_rsi(rising_prices)
        assert rsi_rising > 70  # 과매수 구간

        falling_prices = [200, 190, 180, 170, 160, 150, 140, 130, 120, 110, 100] * 2
        rsi_falling = mock_calculate_rsi(falling_prices)
        assert rsi_falling < 30  # 과매도 구간

    @pytest.mark.unit
    def test_macd_calculation(self, sample_price_data):
        """MACD 지표 계산 테스트"""
        # MACD 계산 함수 (구현 예정)
        # from services.technical_analysis import calculate_macd
        # macd_data = calculate_macd(sample_price_data['close'])

        # 현재는 모의 계산
        def mock_calculate_macd(prices, fast=12, slow=26, signal=9):
            """MACD 계산 모의 함수"""
            if len(prices) < slow:
                return None

            # EMA 계산 모의
            def calculate_ema(data, period):
                alpha = 2 / (period + 1)
                ema = [data[0]]
                for price in data[1:]:
                    ema.append(alpha * price + (1 - alpha) * ema[-1])
                return ema

            ema12 = calculate_ema(prices, fast)
            ema26 = calculate_ema(prices, slow)

            macd_line = [ema12[i] - ema26[i] for i in range(len(ema26))]
            signal_line = calculate_ema(macd_line, signal)
            histogram = [macd_line[i] - signal_line[i] for i in range(len(signal_line))]

            return {
                'macd': macd_line[-1],
                'signal': signal_line[-1],
                'histogram': histogram[-1]
            }

        macd_data = mock_calculate_macd(sample_price_data['close'].values)

        assert macd_data is not None
        assert 'macd' in macd_data
        assert 'signal' in macd_data
        assert 'histogram' in macd_data

        # 히스토그램은 MACD선에서 시그널선을 뺀 값
        expected_histogram = macd_data['macd'] - macd_data['signal']
        assert abs(macd_data['histogram'] - expected_histogram) < 1e-10

    @pytest.mark.unit
    def test_bollinger_bands(self, sample_price_data):
        """볼린저 밴드 계산 테스트"""
        def mock_calculate_bollinger_bands(prices, period=20, std_dev=2):
            """볼린저 밴드 계산 모의 함수"""
            if len(prices) < period:
                return None

            recent_prices = prices[-period:]
            sma = np.mean(recent_prices)
            std = np.std(recent_prices)

            upper_band = sma + (std_dev * std)
            lower_band = sma - (std_dev * std)

            return {
                'upper': upper_band,
                'middle': sma,
                'lower': lower_band
            }

        bb_data = mock_calculate_bollinger_bands(sample_price_data['close'].values)

        assert bb_data is not None
        assert bb_data['upper'] > bb_data['middle']
        assert bb_data['middle'] > bb_data['lower']

        # 상단밴드와 하단밴드 간 거리는 4 표준편차
        std = np.std(sample_price_data['close'].values[-20:])
        expected_width = 4 * std
        actual_width = bb_data['upper'] - bb_data['lower']
        assert abs(actual_width - expected_width) < 1e-10

    @pytest.mark.unit
    def test_moving_averages(self, sample_price_data):
        """이동평균선 계산 테스트"""
        def mock_calculate_moving_averages(prices):
            """이동평균선 계산 모의 함수"""
            if len(prices) < 26:
                return None

            sma_5 = np.mean(prices[-5:])
            sma_20 = np.mean(prices[-20:])

            # EMA 계산
            def calculate_ema(data, period):
                alpha = 2 / (period + 1)
                ema = data[0]
                for price in data[1:]:
                    ema = alpha * price + (1 - alpha) * ema
                return ema

            ema_12 = calculate_ema(prices, 12)
            ema_26 = calculate_ema(prices, 26)

            return {
                'sma_5': sma_5,
                'sma_20': sma_20,
                'ema_12': ema_12,
                'ema_26': ema_26
            }

        ma_data = mock_calculate_moving_averages(sample_price_data['close'].values)

        assert ma_data is not None
        assert all(key in ma_data for key in ['sma_5', 'sma_20', 'ema_12', 'ema_26'])

        # SMA는 해당 기간의 산술평균과 일치해야 함
        expected_sma_5 = np.mean(sample_price_data['close'].values[-5:])
        assert abs(ma_data['sma_5'] - expected_sma_5) < 1e-10


class TestTradingSignals:
    """매매 신호 생성 테스트"""

    @pytest.mark.unit
    def test_buy_signal_generation(self, mock_technical_indicators):
        """매수 신호 생성 테스트"""
        # 매수 신호 조건 (구현 예정)
        # from services.signal_generator import generate_buy_signal

        # 현재는 모의 신호 생성
        def mock_generate_buy_signal(indicators, strategy='low_risk'):
            """매수 신호 생성 모의 함수"""
            conditions = []

            # RSI 과매도 조건
            if strategy == 'low_risk':
                conditions.append(30 <= indicators['rsi'] <= 70)
            elif strategy == 'high_risk':
                conditions.append(20 <= indicators['rsi'] <= 80)

            # MACD 골든크로스
            conditions.append(indicators['macd']['macd'] > indicators['macd']['signal'])

            # 가격이 볼린저 밴드 하단 근처
            current_price = 50000000  # 현재가 예시
            conditions.append(current_price <= indicators['bollinger_bands']['lower'] * 1.02)

            return {
                'signal': 'BUY' if all(conditions) else 'HOLD',
                'conditions_met': conditions,
                'confidence': sum(conditions) / len(conditions)
            }

        # 강한 매수 신호 시나리오
        strong_buy_indicators = {
            'rsi': 35.0,  # 과매도 구간
            'macd': {'macd': 0.15, 'signal': 0.10, 'histogram': 0.05},  # 골든크로스
            'bollinger_bands': {'upper': 51000000, 'middle': 50000000, 'lower': 49000000}
        }

        signal = mock_generate_buy_signal(strong_buy_indicators, 'low_risk')
        assert signal['signal'] == 'BUY'
        assert signal['confidence'] > 0.8

        # 약한 신호 시나리오
        weak_indicators = {
            'rsi': 75.0,  # 과매수
            'macd': {'macd': -0.10, 'signal': -0.05, 'histogram': -0.05},  # 데드크로스
            'bollinger_bands': {'upper': 51000000, 'middle': 50000000, 'lower': 49000000}
        }

        signal = mock_generate_buy_signal(weak_indicators, 'low_risk')
        assert signal['signal'] == 'HOLD'
        assert signal['confidence'] < 0.5

    @pytest.mark.unit
    def test_sell_signal_generation(self, mock_technical_indicators):
        """매도 신호 생성 테스트"""
        def mock_generate_sell_signal(indicators, current_position, strategy='low_risk'):
            """매도 신호 생성 모의 함수"""
            if not current_position:
                return {'signal': 'HOLD', 'reason': 'No position'}

            current_price = 50000000
            entry_price = current_position.get('entry_price', 50000000)
            profit_rate = (current_price - entry_price) / entry_price

            # 손절매 조건
            if strategy == 'low_risk' and profit_rate <= -0.02:  # -2%
                return {'signal': 'SELL', 'reason': 'Stop Loss', 'urgency': 'HIGH'}

            # 익절 조건
            if strategy == 'low_risk' and profit_rate >= 0.04:  # +4%
                return {'signal': 'SELL', 'reason': 'Take Profit', 'urgency': 'MEDIUM'}

            # 기술적 매도 신호
            if indicators['rsi'] > 70 and indicators['macd']['macd'] < indicators['macd']['signal']:
                return {'signal': 'SELL', 'reason': 'Technical Overbought', 'urgency': 'LOW'}

            return {'signal': 'HOLD', 'reason': 'No sell condition met'}

        # 손절매 시나리오
        position_with_loss = {'entry_price': 50000000, 'quantity': 0.001}
        with patch('__main__.current_price', 49000000):  # -2% 손실
            signal = mock_generate_sell_signal(mock_technical_indicators, position_with_loss, 'low_risk')
            assert signal['signal'] == 'SELL'
            assert signal['reason'] == 'Stop Loss'
            assert signal['urgency'] == 'HIGH'

        # 익절 시나리오
        position_with_profit = {'entry_price': 48000000, 'quantity': 0.001}  # +4.17% 수익
        signal = mock_generate_sell_signal(mock_technical_indicators, position_with_profit, 'low_risk')
        assert signal['signal'] == 'SELL'
        assert signal['reason'] == 'Take Profit'

    @pytest.mark.unit
    def test_signal_priority(self):
        """신호 우선순위 테스트"""
        # 여러 신호가 동시에 발생했을 때 우선순위 처리
        signals = [
            {'type': 'STOP_LOSS', 'priority': 1, 'urgency': 'HIGH'},
            {'type': 'TAKE_PROFIT', 'priority': 2, 'urgency': 'MEDIUM'},
            {'type': 'TECHNICAL_BUY', 'priority': 3, 'urgency': 'LOW'}
        ]

        def mock_prioritize_signals(signal_list):
            """신호 우선순위 정렬"""
            return sorted(signal_list, key=lambda x: x['priority'])

        prioritized = mock_prioritize_signals(signals)
        assert prioritized[0]['type'] == 'STOP_LOSS'
        assert prioritized[1]['type'] == 'TAKE_PROFIT'
        assert prioritized[2]['type'] == 'TECHNICAL_BUY'

    @pytest.mark.unit
    def test_signal_filtering(self):
        """신호 필터링 테스트"""
        # 노이즈 신호 제거 로직
        raw_signals = [
            {'confidence': 0.9, 'type': 'BUY'},
            {'confidence': 0.4, 'type': 'SELL'},  # 낮은 신뢰도
            {'confidence': 0.8, 'type': 'BUY'},
            {'confidence': 0.2, 'type': 'BUY'},   # 낮은 신뢰도
        ]

        def mock_filter_signals(signals, min_confidence=0.6):
            """신뢰도 기준 신호 필터링"""
            return [s for s in signals if s['confidence'] >= min_confidence]

        filtered = mock_filter_signals(raw_signals)
        assert len(filtered) == 2
        assert all(s['confidence'] >= 0.6 for s in filtered)