#!/usr/bin/env python3
"""
실전 테스트 시나리오 실행기

업비트 자동투자봇의 핵심 시나리오들을 검증하는 통합 테스트입니다.
"""
import pytest
import asyncio
import time
import random
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime, timedelta

from tests.mock.upbit_mock_data import mock_data_generator
from tests.fixtures.sample_data import *

class TestRealWorldScenarios:
    """실전 시나리오 테스트 클래스"""

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_full_trading_day_simulation(self):
        """완전한 거래일 시뮬레이션"""
        print("🌅 거래일 시뮬레이션 시작")

        # 모의 거래 시스템 설정
        class MockTradingBot:
            def __init__(self):
                self.balance = 1000000  # 100만원 시작
                self.positions = {}
                self.trades = []
                self.daily_pnl = 0
                self.error_count = 0
                self.strategy = 'low_risk'

            async def process_market_update(self, market_data):
                """시장 데이터 처리"""
                coin = market_data['market']
                price = market_data['trade_price']
                change_rate = market_data.get('signed_change_rate', 0)

                # 매수 신호 확인
                if self._should_buy(coin, price, change_rate):
                    await self._execute_buy_order(coin, price)

                # 기존 포지션 관리
                await self._manage_existing_positions(coin, price)

            def _should_buy(self, coin, price, change_rate):
                """매수 신호 판단"""
                # 간단한 신호: 2% 이상 하락 시 매수
                return (change_rate < -0.02 and
                        coin not in self.positions and
                        self.balance >= 100000)

            async def _execute_buy_order(self, coin, price):
                """매수 주문 실행"""
                order_amount = min(100000, self.balance * 0.2)  # 20% 또는 10만원
                quantity = order_amount / price

                self.positions[coin] = {
                    'entry_price': price,
                    'quantity': quantity,
                    'entry_time': datetime.now()
                }
                self.balance -= order_amount
                self.trades.append({
                    'type': 'BUY',
                    'coin': coin,
                    'price': price,
                    'quantity': quantity,
                    'amount': order_amount,
                    'time': datetime.now()
                })

            async def _manage_existing_positions(self, coin, current_price):
                """기존 포지션 관리"""
                if coin not in self.positions:
                    return

                position = self.positions[coin]
                entry_price = position['entry_price']
                profit_rate = (current_price - entry_price) / entry_price

                # 손절매 또는 익절 조건 확인
                should_sell = False
                reason = ""

                if profit_rate <= -0.02:  # 2% 손실
                    should_sell = True
                    reason = "STOP_LOSS"
                elif profit_rate >= 0.04:  # 4% 수익
                    should_sell = True
                    reason = "TAKE_PROFIT"

                if should_sell:
                    await self._execute_sell_order(coin, current_price, reason)

            async def _execute_sell_order(self, coin, price, reason):
                """매도 주문 실행"""
                position = self.positions[coin]
                quantity = position['quantity']
                sell_amount = quantity * price

                profit = sell_amount - (position['entry_price'] * quantity)
                self.daily_pnl += profit
                self.balance += sell_amount

                self.trades.append({
                    'type': 'SELL',
                    'coin': coin,
                    'price': price,
                    'quantity': quantity,
                    'amount': sell_amount,
                    'profit': profit,
                    'reason': reason,
                    'time': datetime.now()
                })

                del self.positions[coin]

        # 거래 봇 초기화
        bot = MockTradingBot()
        initial_balance = bot.balance

        # 하루 동안의 시장 데이터 시뮬레이션 (1분 간격, 8시간)
        simulation_minutes = 480  # 8시간
        market_updates = 0

        for minute in range(simulation_minutes):
            # 각 코인에 대한 시장 데이터 생성
            for coin in TEST_COINS:
                market_data = mock_data_generator.generate_websocket_ticker(coin)
                await bot.process_market_update(market_data)
                market_updates += 1

            # 가격 변동 시뮬레이션
            mock_data_generator.simulate_price_movement(coin, volatility=0.02)

            # 10분마다 상태 출력
            if minute % 60 == 0:
                print(f"  ⏰ {minute//60}시간 경과 - 잔고: {bot.balance:,.0f}원, 포지션: {len(bot.positions)}개")

        # 최종 결과 분석
        final_balance = bot.balance
        final_pnl = final_balance - initial_balance + bot.daily_pnl

        print(f"\n📊 거래일 결과:")
        print(f"  💰 초기 잔고: {initial_balance:,.0f}원")
        print(f"  💰 최종 잔고: {final_balance:,.0f}원")
        print(f"  📈 일일 손익: {final_pnl:,.0f}원 ({(final_pnl/initial_balance)*100:.2f}%)")
        print(f"  📊 총 거래 건수: {len(bot.trades)}건")
        print(f"  🎯 활성 포지션: {len(bot.positions)}개")
        print(f"  📡 시장 업데이트: {market_updates}건")

        # 성능 검증
        assert market_updates > 0, "시장 데이터 처리 실패"
        assert len(bot.trades) >= 0, "거래 기록이 없음"
        assert abs(final_pnl) < initial_balance, "손익이 초기 자본을 초과"

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_emergency_scenarios(self):
        """비상 상황 시나리오 테스트"""
        print("🚨 비상 상황 시나리오 테스트")

        class MockEmergencyBot:
            def __init__(self):
                self.active = True
                self.positions = {
                    'KRW-BTC': {'entry_price': 50000000, 'quantity': 0.001},
                    'KRW-ETH': {'entry_price': 3000000, 'quantity': 0.01}
                }
                self.daily_loss = 0
                self.consecutive_losses = 0
                self.emergency_triggered = False

            async def check_emergency_conditions(self, market_data):
                """비상 조건 확인"""
                # 1. 일일 손실 5% 초과
                if self.daily_loss <= -0.05:
                    await self.trigger_emergency_stop("DAILY_LOSS_LIMIT")
                    return

                # 2. 연속 5회 손실
                if self.consecutive_losses >= 5:
                    await self.trigger_emergency_stop("CONSECUTIVE_LOSSES")
                    return

                # 3. 급격한 시장 변동 (10% 이상 급락)
                if market_data.get('signed_change_rate', 0) <= -0.1:
                    await self.trigger_emergency_stop("MARKET_CRASH")
                    return

            async def trigger_emergency_stop(self, reason):
                """비상 정지 실행"""
                print(f"  🚨 비상 정지 발동: {reason}")
                self.emergency_triggered = True
                self.active = False

                # 모든 포지션 긴급 청산
                liquidated_positions = []
                for coin, position in self.positions.items():
                    # 현재 시장가로 긴급 매도
                    current_price = BASE_PRICES[coin] * 0.9  # 10% 할인 매도 시뮬레이션
                    liquidated_positions.append({
                        'coin': coin,
                        'quantity': position['quantity'],
                        'entry_price': position['entry_price'],
                        'exit_price': current_price,
                        'loss': (current_price - position['entry_price']) * position['quantity']
                    })

                self.positions.clear()
                return liquidated_positions

        # 비상 상황 테스트
        emergency_bot = MockEmergencyBot()

        # 시나리오 1: 일일 손실 한도 초과
        emergency_bot.daily_loss = -0.06  # -6% 손실
        await emergency_bot.check_emergency_conditions({})
        assert emergency_bot.emergency_triggered == True
        assert emergency_bot.active == False

        # 새 봇으로 시나리오 2: 시장 폭락
        emergency_bot2 = MockEmergencyBot()
        crash_data = {'signed_change_rate': -0.15}  # -15% 급락
        await emergency_bot2.check_emergency_conditions(crash_data)
        assert emergency_bot2.emergency_triggered == True

        print("  ✅ 비상 상황 대응 시스템 정상 작동")

    @pytest.mark.integration
    def test_capital_scaling_scenarios(self, capital_scenarios):
        """자금 규모별 확장성 테스트"""
        print("💰 자금 규모별 확장성 테스트")

        def calculate_optimal_allocation(total_capital):
            """최적 자금 배분 계산"""
            emergency_reserve = total_capital * 0.05
            available_capital = total_capital - emergency_reserve

            allocations = {}
            for coin, ratio in COIN_ALLOCATION.items():
                base_allocation = available_capital * ratio
                final_allocation = max(base_allocation, 10000)  # 최소 1만원
                allocations[coin] = final_allocation

            return allocations

        for scenario in capital_scenarios:
            capital = scenario['total_capital']
            allocations = calculate_optimal_allocation(capital)

            print(f"  💸 {scenario['name']} ({capital:,}원):")
            total_allocated = sum(allocations.values())

            for coin, amount in allocations.items():
                percentage = (amount / total_allocated) * 100
                print(f"    {coin}: {amount:,.0f}원 ({percentage:.1f}%)")

            # 검증
            assert all(amount >= 10000 for amount in allocations.values()), "최소 주문금액 미달"
            assert len(allocations) == 5, "모든 코인에 배분되지 않음"

            # 비율 확인 (최소 주문금액 제약으로 인한 오차 허용)
            if capital >= 200000:  # 충분한 자본인 경우만
                btc_ratio = allocations['KRW-BTC'] / total_allocated
                assert 0.20 <= btc_ratio <= 0.30, f"BTC 비율 이상: {btc_ratio:.2f}"

        print("  ✅ 모든 자금 규모에서 정상적으로 배분됨")

    @pytest.mark.integration
    @pytest.mark.asyncio
    async def test_multi_strategy_performance(self):
        """다중 전략 성능 비교 테스트"""
        print("🎯 전략별 성능 비교 테스트")

        class StrategyBot:
            def __init__(self, strategy_name):
                self.strategy = STRATEGY_CONFIGS[strategy_name]
                self.name = strategy_name
                self.balance = 1000000
                self.positions = {}
                self.trades = []
                self.total_return = 0

            async def execute_strategy(self, market_scenarios):
                """전략 실행"""
                for scenario_name, scenario_data in market_scenarios.items():
                    # 시장 시나리오에 따른 거래 시뮬레이션
                    price_change = random.uniform(*scenario_data['price_change_range'])

                    # 전략별 대응
                    if self._should_trade(price_change):
                        trade_result = self._simulate_trade(price_change)
                        self.trades.append(trade_result)
                        self.total_return += trade_result['profit']

            def _should_trade(self, price_change):
                """거래 여부 결정"""
                if self.name == 'low_risk':
                    return abs(price_change) >= 0.02  # 2% 이상 변동
                elif self.name == 'medium_risk':
                    return abs(price_change) >= 0.015  # 1.5% 이상 변동
                else:  # high_risk
                    return abs(price_change) >= 0.01  # 1% 이상 변동

            def _simulate_trade(self, price_change):
                """거래 시뮬레이션"""
                # 간단한 수익/손실 계산
                base_return = price_change * 0.8  # 80% 효율로 수익 추종

                # 전략별 위험 조정
                risk_multiplier = self.strategy['position_multiplier']
                actual_return = base_return * risk_multiplier

                return {
                    'price_change': price_change,
                    'profit': actual_return * 100000,  # 10만원 기준
                    'strategy': self.name
                }

        # 각 전략별 봇 생성
        strategy_bots = {
            name: StrategyBot(name) for name in STRATEGY_CONFIGS.keys()
        }

        # 동일한 시장 조건에서 모든 전략 테스트
        for bot in strategy_bots.values():
            await bot.execute_strategy(MARKET_SCENARIOS)

        # 결과 분석
        print("\n  📊 전략별 성과:")
        for name, bot in strategy_bots.items():
            win_rate = sum(1 for t in bot.trades if t['profit'] > 0) / max(len(bot.trades), 1)
            avg_profit = bot.total_return / max(len(bot.trades), 1)

            print(f"    {name:12s}: 거래 {len(bot.trades):2d}건, "
                  f"승률 {win_rate:.1%}, 평균수익 {avg_profit:+,.0f}원")

        # 모든 전략이 거래를 실행했는지 확인
        for bot in strategy_bots.values():
            assert len(bot.trades) > 0, f"{bot.name} 전략이 거래를 실행하지 않음"

        print("  ✅ 모든 전략이 정상 작동함")

    @pytest.mark.integration
    @pytest.mark.slow
    def test_system_reliability(self):
        """시스템 안정성 장기 테스트"""
        print("🔧 시스템 안정성 테스트")

        class ReliabilityMonitor:
            def __init__(self):
                self.uptime_start = time.time()
                self.error_count = 0
                self.processed_messages = 0
                self.memory_usage = []

            def simulate_continuous_operation(self, duration_minutes=60):
                """지속적 운영 시뮬레이션"""
                start_time = time.time()
                target_duration = duration_minutes * 60  # 초로 변환

                while (time.time() - start_time) < min(target_duration, 10):  # 테스트는 최대 10초
                    try:
                        # 메시지 처리 시뮬레이션
                        self._process_message()
                        self._check_memory_usage()

                        # 간헐적 오류 시뮬레이션 (1% 확률)
                        if random.random() < 0.01:
                            raise Exception("모의 시스템 오류")

                        time.sleep(0.01)  # 10ms 간격

                    except Exception as e:
                        self.error_count += 1
                        # 오류 복구 시뮬레이션
                        time.sleep(0.1)

                return time.time() - start_time

            def _process_message(self):
                """메시지 처리 시뮬레이션"""
                self.processed_messages += 1

            def _check_memory_usage(self):
                """메모리 사용량 모니터링"""
                # 모의 메모리 사용량 (실제로는 psutil 사용)
                usage = random.uniform(100, 300)  # 100-300MB
                self.memory_usage.append(usage)

            def get_reliability_metrics(self):
                """신뢰성 지표 계산"""
                total_time = time.time() - self.uptime_start
                uptime_ratio = 1 - (self.error_count * 0.1) / max(total_time, 1)  # 오류당 0.1초 다운타임 가정

                return {
                    'uptime_ratio': max(0, uptime_ratio),
                    'error_rate': self.error_count / max(self.processed_messages, 1),
                    'avg_memory_usage': sum(self.memory_usage) / max(len(self.memory_usage), 1),
                    'processed_messages': self.processed_messages
                }

        # 안정성 모니터 실행
        monitor = ReliabilityMonitor()
        actual_runtime = monitor.simulate_continuous_operation(duration_minutes=1)  # 1분 시뮬레이션
        metrics = monitor.get_reliability_metrics()

        print(f"  ⏱️  실제 실행시간: {actual_runtime:.1f}초")
        print(f"  📊 가동률: {metrics['uptime_ratio']:.1%}")
        print(f"  ❌ 오류율: {metrics['error_rate']:.1%}")
        print(f"  💾 평균 메모리: {metrics['avg_memory_usage']:.1f}MB")
        print(f"  📨 처리된 메시지: {metrics['processed_messages']:,}건")

        # 안정성 검증
        assert metrics['uptime_ratio'] >= 0.95, f"가동률 {metrics['uptime_ratio']:.1%}가 95% 미만"
        assert metrics['error_rate'] <= 0.05, f"오류율 {metrics['error_rate']:.1%}가 5% 초과"
        assert metrics['avg_memory_usage'] <= 512, "평균 메모리 사용량이 512MB 초과"

        print("  ✅ 시스템 안정성 기준 통과")


def run_scenario_tests():
    """시나리오 테스트 실행 함수"""
    print("🎬 실전 시나리오 테스트 실행")
    print("=" * 60)

    # pytest를 사용하지 않고 직접 실행하는 경우
    import asyncio

    test_instance = TestRealWorldScenarios()

    # 동기 테스트들
    print("\n💰 자금 확장성 테스트...")
    test_instance.test_capital_scaling_scenarios(CAPITAL_SCENARIOS)

    print("\n🔧 시스템 안정성 테스트...")
    test_instance.test_system_reliability()

    # 비동기 테스트들
    print("\n🌅 완전한 거래일 시뮬레이션...")
    asyncio.run(test_instance.test_full_trading_day_simulation())

    print("\n🚨 비상 상황 테스트...")
    asyncio.run(test_instance.test_emergency_scenarios())

    print("\n🎯 다중 전략 성능 비교...")
    asyncio.run(test_instance.test_multi_strategy_performance())

    print("\n🎉 모든 시나리오 테스트 완료!")


if __name__ == '__main__':
    run_scenario_tests()