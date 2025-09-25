"""
자금 관리 시스템 단위 테스트

테스트 범위:
- 동적 자금 배분
- 리스크 관리 규칙
- 포지션 사이즈 계산
- 손실 한도 관리
"""
import pytest
from unittest.mock import Mock
from decimal import Decimal

class TestCapitalManagement:
    """자금 관리 시스템 테스트 클래스"""

    @pytest.fixture
    def capital_manager(self):
        """자금 관리자 모의 객체"""
        # 실제 구현 시 import할 클래스
        # from services.capital_manager import CapitalManager
        # return CapitalManager()

        class MockCapitalManager:
            def __init__(self):
                self.MIN_ORDER_AMOUNT = 10000
                self.EMERGENCY_RESERVE_RATIO = 0.05
                self.COIN_ALLOCATION = {
                    'KRW-BTC': 0.25,
                    'KRW-ETH': 0.25,
                    'KRW-XRP': 0.20,
                    'KRW-SOL': 0.15,
                    'KRW-ADA': 0.15
                }

            def calculate_allocation(self, total_capital):
                """자금 배분 계산"""
                available_capital = total_capital * (1 - self.EMERGENCY_RESERVE_RATIO)
                allocation = {}

                for coin, ratio in self.COIN_ALLOCATION.items():
                    base_amount = available_capital * ratio
                    allocation[coin] = max(base_amount, self.MIN_ORDER_AMOUNT)

                return allocation

            def get_position_size(self, coin, total_capital, strategy='low_risk'):
                """포지션 사이즈 계산"""
                allocation = self.calculate_allocation(total_capital)
                base_size = allocation.get(coin, self.MIN_ORDER_AMOUNT)

                # 전략별 조정
                strategy_multipliers = {
                    'low_risk': 0.5,
                    'medium_risk': 0.7,
                    'high_risk': 1.0
                }

                multiplier = strategy_multipliers.get(strategy, 0.5)
                return max(base_size * multiplier, self.MIN_ORDER_AMOUNT)

        return MockCapitalManager()

    @pytest.mark.unit
    @pytest.mark.parametrize("total_capital,expected_btc_allocation", [
        (50000, 11875),      # 5만원 → BTC: 25% * 95% * 50000 = 11875
        (500000, 118750),    # 50만원 → BTC: 118750
        (5000000, 1187500),  # 500만원 → BTC: 1187500
        (50000000, 11875000), # 5천만원 → BTC: 11875000
        (500000000, 118750000) # 5억원 → BTC: 118750000
    ])
    def test_capital_scaling(self, capital_manager, total_capital, expected_btc_allocation):
        """자금 규모별 배분 테스트"""
        allocation = capital_manager.calculate_allocation(total_capital)

        # BTC 배분 검증
        assert allocation['KRW-BTC'] == expected_btc_allocation

        # 최소 주문금액 보장
        for coin, amount in allocation.items():
            assert amount >= capital_manager.MIN_ORDER_AMOUNT

        # 총 배분비율 검증 (비상자금 제외)
        total_allocated = sum(allocation.values())
        expected_total = total_capital * 0.95  # 5% 비상자금 제외

        # 최소 주문금액으로 인한 차이 허용
        allocation_ratio = total_allocated / expected_total
        assert 0.95 <= allocation_ratio <= 1.1

    @pytest.mark.unit
    def test_minimum_order_constraint(self, capital_manager):
        """최소 주문금액 제약 테스트"""
        # 극소 자본 (5개 코인 * 1만원 = 5만원 미만)
        small_capital = 40000

        allocation = capital_manager.calculate_allocation(small_capital)

        # 모든 코인이 최소 주문금액 이상
        for coin, amount in allocation.items():
            assert amount >= capital_manager.MIN_ORDER_AMOUNT

        # 총 배분이 원래 자본보다 클 수 있음 (최소 주문금액 때문에)
        total_allocated = sum(allocation.values())
        print(f"소액 테스트: 원본 {small_capital:,}원 → 배분 {total_allocated:,}원")

    @pytest.mark.unit
    @pytest.mark.parametrize("strategy,expected_multiplier", [
        ('low_risk', 0.5),
        ('medium_risk', 0.7),
        ('high_risk', 1.0),
        ('invalid_strategy', 0.5)  # 기본값
    ])
    def test_strategy_based_position_sizing(self, capital_manager, strategy, expected_multiplier):
        """전략별 포지션 사이즈 테스트"""
        total_capital = 1000000  # 100만원
        coin = 'KRW-BTC'

        position_size = capital_manager.get_position_size(coin, total_capital, strategy)

        # 기본 배분 계산
        allocation = capital_manager.calculate_allocation(total_capital)
        base_size = allocation[coin]
        expected_size = max(base_size * expected_multiplier, capital_manager.MIN_ORDER_AMOUNT)

        assert position_size == expected_size

    @pytest.mark.unit
    def test_emergency_reserve(self, capital_manager):
        """비상 자금 보존 테스트"""
        total_capital = 1000000
        allocation = capital_manager.calculate_allocation(total_capital)

        total_allocated = sum(allocation.values())
        emergency_reserve = total_capital - total_allocated

        # 비상 자금이 5% 근처인지 확인 (최소 주문금액 제약으로 정확히 5%가 아닐 수 있음)
        reserve_ratio = emergency_reserve / total_capital
        assert 0.03 <= reserve_ratio <= 0.07  # 3-7% 범위 허용

    @pytest.mark.unit
    def test_coin_allocation_ratios(self, capital_manager):
        """코인별 배분 비율 테스트"""
        total_capital = 10000000  # 충분한 자본 (최소 주문금액 제약 무시)
        allocation = capital_manager.calculate_allocation(total_capital)

        # 각 코인별 실제 비율 계산
        total_allocated = sum(allocation.values())
        actual_ratios = {coin: amount/total_allocated for coin, amount in allocation.items()}

        # 목표 비율과 비교 (±2% 오차 허용)
        for coin, target_ratio in capital_manager.COIN_ALLOCATION.items():
            actual_ratio = actual_ratios[coin]
            assert abs(actual_ratio - target_ratio) <= 0.02


class TestRiskManagement:
    """리스크 관리 테스트"""

    @pytest.fixture
    def risk_manager(self):
        """리스크 관리자 모의 객체"""
        class MockRiskManager:
            def __init__(self):
                self.strategies = {
                    'low_risk': {
                        'stop_loss': 0.02,
                        'take_profit': 0.04,
                        'max_positions': 2,
                        'max_hold_time': 180
                    },
                    'medium_risk': {
                        'stop_loss': 0.03,
                        'take_profit': 0.06,
                        'max_positions': 3,
                        'max_hold_time': 300
                    },
                    'high_risk': {
                        'stop_loss': 0.05,
                        'take_profit': 0.10,
                        'max_positions': 5,
                        'max_hold_time': 600
                    }
                }
                self.daily_loss_limit = 0.05  # 일일 5% 손실 한도

            def should_stop_loss(self, entry_price, current_price, strategy):
                """손절매 여부 판단"""
                strategy_config = self.strategies.get(strategy, self.strategies['low_risk'])
                loss_ratio = (entry_price - current_price) / entry_price
                return loss_ratio >= strategy_config['stop_loss']

            def should_take_profit(self, entry_price, current_price, strategy):
                """익절 여부 판단"""
                strategy_config = self.strategies.get(strategy, self.strategies['low_risk'])
                profit_ratio = (current_price - entry_price) / entry_price
                return profit_ratio >= strategy_config['take_profit']

            def check_daily_loss_limit(self, current_loss_ratio):
                """일일 손실 한도 확인"""
                return current_loss_ratio >= self.daily_loss_limit

            def get_max_positions(self, strategy):
                """최대 포지션 수 조회"""
                strategy_config = self.strategies.get(strategy, self.strategies['low_risk'])
                return strategy_config['max_positions']

        return MockRiskManager()

    @pytest.mark.unit
    @pytest.mark.parametrize("strategy,entry_price,current_price,should_stop", [
        ('low_risk', 50000000, 49000000, True),    # -2% 손실 → 손절
        ('low_risk', 50000000, 49100000, False),   # -1.8% 손실 → 보유
        ('medium_risk', 50000000, 48500000, True), # -3% 손실 → 손절
        ('medium_risk', 50000000, 48600000, False), # -2.8% 손실 → 보유
        ('high_risk', 50000000, 47500000, True),   # -5% 손실 → 손절
        ('high_risk', 50000000, 47600000, False),  # -4.8% 손실 → 보유
    ])
    def test_stop_loss_logic(self, risk_manager, strategy, entry_price, current_price, should_stop):
        """손절매 로직 테스트"""
        result = risk_manager.should_stop_loss(entry_price, current_price, strategy)
        assert result == should_stop

    @pytest.mark.unit
    @pytest.mark.parametrize("strategy,entry_price,current_price,should_profit", [
        ('low_risk', 50000000, 52000000, True),    # +4% 수익 → 익절
        ('low_risk', 50000000, 51900000, False),   # +3.8% 수익 → 보유
        ('medium_risk', 50000000, 53000000, True), # +6% 수익 → 익절
        ('medium_risk', 50000000, 52900000, False), # +5.8% 수익 → 보유
        ('high_risk', 50000000, 55000000, True),   # +10% 수익 → 익절
        ('high_risk', 50000000, 54900000, False),  # +9.8% 수익 → 보유
    ])
    def test_take_profit_logic(self, risk_manager, strategy, entry_price, current_price, should_profit):
        """익절 로직 테스트"""
        result = risk_manager.should_take_profit(entry_price, current_price, strategy)
        assert result == should_profit

    @pytest.mark.unit
    def test_daily_loss_limit(self, risk_manager):
        """일일 손실 한도 테스트"""
        # 한도 미만
        assert risk_manager.check_daily_loss_limit(0.03) == False  # 3% 손실

        # 한도 도달
        assert risk_manager.check_daily_loss_limit(0.05) == True   # 5% 손실

        # 한도 초과
        assert risk_manager.check_daily_loss_limit(0.07) == True   # 7% 손실

    @pytest.mark.unit
    def test_max_positions_by_strategy(self, risk_manager):
        """전략별 최대 포지션 수 테스트"""
        assert risk_manager.get_max_positions('low_risk') == 2
        assert risk_manager.get_max_positions('medium_risk') == 3
        assert risk_manager.get_max_positions('high_risk') == 5
        assert risk_manager.get_max_positions('invalid') == 2  # 기본값


class TestPositionCalculator:
    """포지션 계산기 테스트"""

    @pytest.mark.unit
    def test_btc_position_calculation(self):
        """BTC 포지션 계산 테스트"""
        def calculate_btc_position(capital, btc_price, allocation_ratio=0.25):
            """BTC 포지션 계산"""
            allocated_amount = capital * allocation_ratio * 0.95  # 5% 비상자금 제외
            btc_quantity = allocated_amount / btc_price
            return {
                'allocated_krw': allocated_amount,
                'btc_quantity': btc_quantity,
                'btc_value': btc_quantity * btc_price
            }

        # 다양한 시나리오 테스트
        test_cases = [
            {'capital': 100000, 'btc_price': 50000000},    # 10만원, BTC 5천만원
            {'capital': 1000000, 'btc_price': 60000000},   # 100만원, BTC 6천만원
            {'capital': 10000000, 'btc_price': 45000000},  # 1천만원, BTC 4천5백만원
        ]

        for case in test_cases:
            position = calculate_btc_position(case['capital'], case['btc_price'])

            # 배분 비율 확인 (25% * 95% = 23.75%)
            expected_allocation = case['capital'] * 0.25 * 0.95
            assert abs(position['allocated_krw'] - expected_allocation) < 1

            # BTC 수량 확인
            expected_quantity = expected_allocation / case['btc_price']
            assert abs(position['btc_quantity'] - expected_quantity) < 1e-8

            # 가치 검증
            assert abs(position['btc_value'] - position['allocated_krw']) < 1

    @pytest.mark.unit
    def test_multi_coin_position_balance(self):
        """다중 코인 포지션 균형 테스트"""
        def calculate_all_positions(total_capital, coin_prices):
            """모든 코인 포지션 계산"""
            allocation_ratios = {
                'KRW-BTC': 0.25,
                'KRW-ETH': 0.25,
                'KRW-XRP': 0.20,
                'KRW-SOL': 0.15,
                'KRW-ADA': 0.15
            }

            positions = {}
            available_capital = total_capital * 0.95  # 5% 비상자금 제외

            for coin, ratio in allocation_ratios.items():
                allocated_amount = max(available_capital * ratio, 10000)  # 최소 1만원
                coin_price = coin_prices.get(coin, 1)
                quantity = allocated_amount / coin_price

                positions[coin] = {
                    'allocated_krw': allocated_amount,
                    'quantity': quantity,
                    'coin_value': quantity * coin_price
                }

            return positions

        # 테스트 데이터
        total_capital = 5000000  # 500만원
        coin_prices = {
            'KRW-BTC': 50000000,   # 5천만원
            'KRW-ETH': 3000000,    # 300만원
            'KRW-XRP': 500,        # 500원
            'KRW-SOL': 100000,     # 10만원
            'KRW-ADA': 300         # 300원
        }

        positions = calculate_all_positions(total_capital, coin_prices)

        # 모든 포지션이 생성되었는지 확인
        assert len(positions) == 5

        # 각 포지션이 최소 금액 이상인지 확인
        for coin, position in positions.items():
            assert position['allocated_krw'] >= 10000

        # 총 배분 금액이 합리적인지 확인
        total_allocated = sum(pos['allocated_krw'] for pos in positions.values())
        expected_total = total_capital * 0.95

        # 최소 주문금액 제약으로 인한 차이 허용
        assert 0.95 <= total_allocated / expected_total <= 1.1

    @pytest.mark.unit
    def test_fractional_shares_handling(self):
        """소수 지분 처리 테스트"""
        def handle_fractional_shares(allocated_amount, coin_price, min_trade_unit=0.00000001):
            """소수 지분 처리 (업비트 최소 거래 단위 고려)"""
            raw_quantity = allocated_amount / coin_price

            # 최소 거래 단위로 내림 처리
            trade_quantity = int(raw_quantity / min_trade_unit) * min_trade_unit

            # 실제 사용 금액
            actual_amount = trade_quantity * coin_price

            # 남은 금액
            remaining_amount = allocated_amount - actual_amount

            return {
                'trade_quantity': trade_quantity,
                'actual_amount': actual_amount,
                'remaining_amount': remaining_amount,
                'utilization_rate': actual_amount / allocated_amount
            }

        # BTC 소수점 처리 테스트
        btc_result = handle_fractional_shares(118750, 50000000)  # 50만원 자본의 BTC 배분

        assert btc_result['trade_quantity'] > 0
        assert btc_result['actual_amount'] <= 118750
        assert btc_result['remaining_amount'] >= 0
        assert btc_result['utilization_rate'] > 0.99  # 99% 이상 활용

        # 소액 코인 처리 테스트
        xrp_result = handle_fractional_shares(95000, 500)  # XRP 500원

        assert xrp_result['trade_quantity'] > 0
        assert xrp_result['utilization_rate'] > 0.999  # 거의 100% 활용