"""
설정 파일 테스트
"""

import pytest
import os
from config.settings import (
    Settings, SCALABLE_CAPITAL_MANAGER, RISK_STRATEGIES,
    get_position_size, get_scaling_tier
)


class TestSettings:
    """설정 관련 테스트"""

    def test_scalable_capital_manager_structure(self):
        """확장 가능한 자금 관리 구조 테스트"""
        # 필수 키 존재 확인
        assert "MIN_ORDER_AMOUNT" in SCALABLE_CAPITAL_MANAGER
        assert "EMERGENCY_RESERVE_RATIO" in SCALABLE_CAPITAL_MANAGER
        assert "COIN_ALLOCATION" in SCALABLE_CAPITAL_MANAGER

        # 코인별 가중치 합계가 1.0인지 확인
        total_allocation = sum(SCALABLE_CAPITAL_MANAGER["COIN_ALLOCATION"].values())
        assert abs(total_allocation - 1.0) < 0.01, f"가중치 합계가 1.0이 아님: {total_allocation}"

        # 5개 코인 설정 확인
        expected_coins = ["KRW-BTC", "KRW-ETH", "KRW-XRP", "KRW-SOL", "KRW-ADA"]
        actual_coins = list(SCALABLE_CAPITAL_MANAGER["COIN_ALLOCATION"].keys())
        assert set(actual_coins) == set(expected_coins)

    def test_risk_strategies_structure(self):
        """3단계 리스크 전략 구조 테스트"""
        expected_strategies = ["LOW_RISK", "MEDIUM_RISK", "HIGH_RISK"]

        for strategy in expected_strategies:
            assert strategy in RISK_STRATEGIES

            strategy_config = RISK_STRATEGIES[strategy]
            # 필수 필드 확인
            required_fields = [
                "stop_loss_percent", "take_profit_percent",
                "max_hold_minutes", "rsi_range", "max_positions"
            ]
            for field in required_fields:
                assert field in strategy_config, f"{strategy}에 {field} 필드가 없음"

            # 손익비 1:2 비율 확인
            stop_loss = strategy_config["stop_loss_percent"]
            take_profit = strategy_config["take_profit_percent"]
            ratio = take_profit / stop_loss
            assert abs(ratio - 2.0) < 0.1, f"{strategy} 손익비가 1:2가 아님: {ratio}"

    def test_position_size_calculation(self):
        """포지션 크기 계산 테스트"""
        # 5만원 케이스
        balance_50k = 50000
        btc_position = get_position_size(balance_50k, "KRW-BTC")
        expected_btc = int(50000 * 0.95 * 0.25)  # 5% 비상자금 제외, BTC 25% 할당
        assert btc_position == max(expected_btc, 10000)

        # 500만원 케이스
        balance_5m = 5000000
        eth_position = get_position_size(balance_5m, "KRW-ETH")
        expected_eth = int(5000000 * 0.95 * 0.25)  # ETH 25% 할당
        assert eth_position == expected_eth

        # 5억원 케이스
        balance_500m = 500000000
        xrp_position = get_position_size(balance_500m, "KRW-XRP")
        expected_xrp = int(500000000 * 0.95 * 0.20)  # XRP 20% 할당
        assert xrp_position == expected_xrp

        # 최소 주문 금액 보장 테스트
        balance_small = 30000
        ada_position = get_position_size(balance_small, "KRW-ADA")
        assert ada_position >= SCALABLE_CAPITAL_MANAGER["MIN_ORDER_AMOUNT"]

    def test_scaling_tier_classification(self):
        """자금 규모별 티어 분류 테스트"""
        # SMALL 티어
        assert get_scaling_tier(50000) == "SMALL"
        assert get_scaling_tier(300000) == "SMALL"

        # MEDIUM 티어
        assert get_scaling_tier(1000000) == "MEDIUM"
        assert get_scaling_tier(3000000) == "MEDIUM"

        # LARGE 티어
        assert get_scaling_tier(10000000) == "LARGE"
        assert get_scaling_tier(30000000) == "LARGE"

        # ENTERPRISE 티어
        assert get_scaling_tier(100000000) == "ENTERPRISE"
        assert get_scaling_tier(500000000) == "ENTERPRISE"

        # 범위 초과 케이스
        assert get_scaling_tier(1000000000) == "ENTERPRISE"  # 5억 초과
        assert get_scaling_tier(30000) == "SMALL"  # 5만 미만

    def test_position_allocation_sum(self):
        """전체 잔고 대비 포지션 합계 테스트"""
        test_balance = 1000000  # 100만원
        total_allocated = 0

        for coin in SCALABLE_CAPITAL_MANAGER["COIN_ALLOCATION"]:
            position_size = get_position_size(test_balance, coin)
            total_allocated += position_size

        # 비상자금(5%) 제외한 95% 범위 내에서 할당되어야 함
        expected_max = test_balance * 0.95
        assert total_allocated <= expected_max * 1.01  # 1% 허용 오차

    def test_risk_progression(self):
        """리스크 전략별 위험도 진행 테스트"""
        low = RISK_STRATEGIES["LOW_RISK"]
        medium = RISK_STRATEGIES["MEDIUM_RISK"]
        high = RISK_STRATEGIES["HIGH_RISK"]

        # 손절매율 진행: LOW < MEDIUM < HIGH
        assert low["stop_loss_percent"] < medium["stop_loss_percent"] < high["stop_loss_percent"]

        # 익절율 진행: LOW < MEDIUM < HIGH
        assert low["take_profit_percent"] < medium["take_profit_percent"] < high["take_profit_percent"]

        # 최대 보유시간 진행: LOW < MEDIUM < HIGH
        assert low["max_hold_minutes"] < medium["max_hold_minutes"] < high["max_hold_minutes"]

        # 최대 포지션 수 진행: LOW < MEDIUM < HIGH
        assert low["max_positions"] < medium["max_positions"] < high["max_positions"]

    @pytest.mark.parametrize("balance,expected_positions", [
        (50000, 5),      # 5만원 → 5개 포지션 (각 1만원)
        (500000, 5),     # 50만원 → 5개 포지션
        (5000000, 5),    # 500만원 → 5개 포지션
        (50000000, 5),   # 5천만원 → 5개 포지션
        (500000000, 5),  # 5억원 → 5개 포지션
    ])
    def test_all_coins_allocation(self, balance, expected_positions):
        """모든 금액 대에서 5개 코인 할당 테스트"""
        allocated_coins = 0

        for coin in SCALABLE_CAPITAL_MANAGER["COIN_ALLOCATION"]:
            position_size = get_position_size(balance, coin)
            if position_size >= SCALABLE_CAPITAL_MANAGER["MIN_ORDER_AMOUNT"]:
                allocated_coins += 1

        assert allocated_coins == expected_positions, f"잔고 {balance:,}원에서 {allocated_coins}개 코인 할당됨 (예상: {expected_positions}개)"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])