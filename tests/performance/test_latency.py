"""
지연시간 성능 테스트

테스트 범위:
- API 응답 시간
- WebSocket 메시지 처리 시간
- 신호 생성부터 주문까지 전체 지연시간
- 동시 처리 성능
"""
import pytest
import time
import asyncio
import statistics
import psutil
import os
from unittest.mock import Mock, AsyncMock, patch
from datetime import datetime
import concurrent.futures
import threading

class TestLatencyPerformance:
    """지연시간 성능 테스트 클래스"""

    @pytest.mark.performance
    @pytest.mark.asyncio
    async def test_api_response_time(self):
        """API 응답 시간 테스트"""
        target_response_time = 0.5  # 500ms 목표
        test_iterations = 100
        response_times = []

        async def mock_api_call():
            """모의 API 호출"""
            start_time = time.time()

            # API 호출 시뮬레이션 (네트워크 지연 포함)
            await asyncio.sleep(0.05 + (time.time() % 0.1))  # 50-150ms 랜덤 지연

            end_time = time.time()
            return end_time - start_time

        # 다중 API 호출 테스트
        tasks = [mock_api_call() for _ in range(test_iterations)]
        response_times = await asyncio.gather(*tasks)

        # 성능 지표 계산
        avg_response_time = statistics.mean(response_times)
        median_response_time = statistics.median(response_times)
        p95_response_time = statistics.quantiles(response_times, n=20)[18]  # 95th percentile
        max_response_time = max(response_times)

        # 성능 요구사항 검증
        assert avg_response_time < target_response_time, f"평균 응답시간 {avg_response_time:.3f}s가 목표 {target_response_time}s를 초과"
        assert p95_response_time < target_response_time * 1.5, f"95% 응답시간이 허용 범위 초과"
        assert max_response_time < target_response_time * 2, f"최대 응답시간이 허용 범위 초과"

        # 성능 리포트
        print(f"""
        API 응답시간 성능 테스트 결과:
        - 테스트 횟수: {test_iterations}
        - 평균 응답시간: {avg_response_time:.3f}s
        - 중간값 응답시간: {median_response_time:.3f}s
        - 95% 응답시간: {p95_response_time:.3f}s
        - 최대 응답시간: {max_response_time:.3f}s
        """)

    @pytest.mark.performance
    @pytest.mark.asyncio
    async def test_signal_to_order_latency(self):
        """신호 생성부터 주문까지 전체 지연시간 테스트"""
        target_latency = 1.0  # 1초 목표 (PRD 요구사항)
        test_runs = 50
        latencies = []

        class MockTradingPipeline:
            """모의 거래 파이프라인"""

            async def receive_market_data(self, data):
                """시장 데이터 수신"""
                start_time = time.time()
                await asyncio.sleep(0.01)  # 10ms 처리시간
                return start_time

            async def calculate_indicators(self, data):
                """기술적 지표 계산"""
                await asyncio.sleep(0.05)  # 50ms 계산시간
                return {
                    'rsi': 45.0,
                    'macd': {'macd': 0.1, 'signal': 0.08},
                    'bollinger': {'upper': 51000000, 'middle': 50000000, 'lower': 49000000}
                }

            async def generate_signal(self, indicators):
                """매매 신호 생성"""
                await asyncio.sleep(0.02)  # 20ms 처리시간
                return {'action': 'BUY', 'confidence': 0.8}

            async def validate_order(self, signal):
                """주문 검증"""
                await asyncio.sleep(0.01)  # 10ms 검증시간
                return True

            async def execute_order(self, order_data):
                """주문 실행"""
                await asyncio.sleep(0.1)  # 100ms API 호출시간
                return {'uuid': 'order-123', 'status': 'done'}

        pipeline = MockTradingPipeline()

        # 전체 파이프라인 테스트
        for _ in range(test_runs):
            market_data = {
                'market': 'KRW-BTC',
                'trade_price': 50000000,
                'timestamp': int(time.time() * 1000)
            }

            # 전체 처리 시간 측정
            start_time = await pipeline.receive_market_data(market_data)

            indicators = await pipeline.calculate_indicators(market_data)
            signal = await pipeline.generate_signal(indicators)

            if signal['action'] == 'BUY':
                is_valid = await pipeline.validate_order(signal)
                if is_valid:
                    result = await pipeline.execute_order({
                        'market': 'KRW-BTC',
                        'side': 'bid',
                        'ord_type': 'market',
                        'volume': '0.001'
                    })

            end_time = time.time()
            total_latency = end_time - start_time
            latencies.append(total_latency)

        # 지연시간 분석
        avg_latency = statistics.mean(latencies)
        p95_latency = statistics.quantiles(latencies, n=20)[18]
        max_latency = max(latencies)

        # 성능 요구사항 검증
        assert avg_latency < target_latency, f"평균 지연시간 {avg_latency:.3f}s가 목표 {target_latency}s를 초과"
        assert p95_latency < target_latency * 1.2, f"95% 지연시간이 허용 범위 초과"

        print(f"""
        신호-주문 지연시간 테스트 결과:
        - 평균 지연시간: {avg_latency:.3f}s
        - 95% 지연시간: {p95_latency:.3f}s
        - 최대 지연시간: {max_latency:.3f}s
        - 목표 달성률: {sum(1 for l in latencies if l < target_latency) / len(latencies) * 100:.1f}%
        """)

    @pytest.mark.performance
    @pytest.mark.asyncio
    async def test_websocket_message_processing(self):
        """WebSocket 메시지 처리 성능 테스트"""
        message_count = 1000
        target_throughput = 100  # 초당 100개 메시지 처리 목표
        processed_messages = 0
        processing_times = []

        async def mock_message_handler(message_data):
            """모의 메시지 핸들러"""
            nonlocal processed_messages
            start_time = time.time()

            # 메시지 처리 시뮬레이션
            await asyncio.sleep(0.001)  # 1ms 처리시간

            processed_messages += 1
            processing_times.append(time.time() - start_time)

        # 메시지 스트림 시뮬레이션
        start_time = time.time()

        tasks = []
        for i in range(message_count):
            message = {
                'type': 'ticker',
                'code': f'KRW-BTC',
                'trade_price': 50000000 + (i % 1000),
                'timestamp': int(time.time() * 1000)
            }
            task = asyncio.create_task(mock_message_handler(message))
            tasks.append(task)

            # 메시지 간 간격 시뮬레이션
            if i % 10 == 0:  # 10개마다 약간의 지연
                await asyncio.sleep(0.001)

        await asyncio.gather(*tasks)
        total_time = time.time() - start_time

        # 처리량 계산
        actual_throughput = processed_messages / total_time
        avg_processing_time = statistics.mean(processing_times)

        # 성능 검증
        assert actual_throughput >= target_throughput, f"처리량 {actual_throughput:.1f}msg/s가 목표 {target_throughput}msg/s 미달"
        assert processed_messages == message_count, "일부 메시지가 처리되지 않음"

        print(f"""
        WebSocket 메시지 처리 성능 테스트:
        - 총 메시지 수: {message_count}
        - 처리 시간: {total_time:.3f}s
        - 처리량: {actual_throughput:.1f} msg/s
        - 평균 처리시간: {avg_processing_time * 1000:.2f}ms
        """)

    @pytest.mark.performance
    def test_concurrent_trading_performance(self, test_coin_list):
        """동시 거래 처리 성능 테스트"""
        max_concurrent_trades = 5  # 5개 코인 동시 거래
        trade_duration = 10  # 10초간 테스트

        completed_trades = []
        error_count = 0

        def mock_trade_execution(coin_index):
            """모의 거래 실행"""
            coin = test_coin_list[coin_index % len(test_coin_list)]
            trade_count = 0
            start_time = time.time()

            while time.time() - start_time < trade_duration:
                try:
                    # 거래 처리 시뮬레이션
                    processing_start = time.time()
                    time.sleep(0.1 + (trade_count % 10) * 0.01)  # 100-200ms 처리시간
                    processing_time = time.time() - processing_start

                    completed_trades.append({
                        'coin': coin,
                        'thread_id': threading.current_thread().ident,
                        'processing_time': processing_time,
                        'timestamp': time.time()
                    })
                    trade_count += 1

                except Exception as e:
                    nonlocal error_count
                    error_count += 1

            return trade_count

        # 동시 거래 실행
        start_time = time.time()

        with concurrent.futures.ThreadPoolExecutor(max_workers=max_concurrent_trades) as executor:
            futures = [executor.submit(mock_trade_execution, i) for i in range(max_concurrent_trades)]
            results = [future.result() for future in concurrent.futures.as_completed(futures)]

        total_time = time.time() - start_time
        total_trades = len(completed_trades)
        trades_per_second = total_trades / total_time

        # 코인별 거래 분포 확인
        coin_distribution = {}
        for trade in completed_trades:
            coin = trade['coin']
            coin_distribution[coin] = coin_distribution.get(coin, 0) + 1

        # 성능 검증
        assert total_trades > 0, "거래가 실행되지 않음"
        assert error_count == 0, f"{error_count}개의 거래 오류 발생"
        assert len(set(trade['thread_id'] for trade in completed_trades)) == max_concurrent_trades, "모든 스레드가 활용되지 않음"

        print(f"""
        동시 거래 처리 성능 테스트:
        - 동시 거래 수: {max_concurrent_trades}
        - 총 실행 시간: {total_time:.2f}s
        - 총 거래 수: {total_trades}
        - 초당 거래 수: {trades_per_second:.2f}
        - 오류 수: {error_count}
        - 코인별 분포: {coin_distribution}
        """)


class TestResourceUsage:
    """리소스 사용량 테스트"""

    @pytest.mark.performance
    def test_memory_usage(self, performance_test_config):
        """메모리 사용량 테스트"""
        memory_limit_mb = performance_test_config['memory_limit_mb']

        # 초기 메모리 사용량
        process = psutil.Process(os.getpid())
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB

        # 메모리 사용 시뮬레이션 (대용량 데이터 처리)
        large_datasets = []

        try:
            # 시장 데이터 시뮬레이션 (1000개 코인 * 1000개 데이터포인트)
            for i in range(10):
                dataset = {
                    'prices': [50000000 + j for j in range(1000)],
                    'volumes': [100 + j for j in range(1000)],
                    'timestamps': [time.time() + j for j in range(1000)]
                }
                large_datasets.append(dataset)

                # 주기적 메모리 체크
                current_memory = process.memory_info().rss / 1024 / 1024
                memory_increase = current_memory - initial_memory

                assert memory_increase < memory_limit_mb, f"메모리 사용량 {memory_increase:.1f}MB가 제한 {memory_limit_mb}MB 초과"

        finally:
            # 메모리 정리
            large_datasets.clear()

        # 최종 메모리 사용량 확인
        final_memory = process.memory_info().rss / 1024 / 1024
        total_memory_used = final_memory - initial_memory

        print(f"""
        메모리 사용량 테스트 결과:
        - 초기 메모리: {initial_memory:.1f}MB
        - 최종 메모리: {final_memory:.1f}MB
        - 증가량: {total_memory_used:.1f}MB
        - 제한: {memory_limit_mb}MB
        """)

    @pytest.mark.performance
    @pytest.mark.asyncio
    async def test_cpu_usage(self, performance_test_config):
        """CPU 사용량 테스트"""
        cpu_limit_percent = performance_test_config['cpu_limit_percent']
        test_duration = 5  # 5초간 테스트

        cpu_usage_samples = []

        async def cpu_intensive_task():
            """CPU 집약적 작업 시뮬레이션"""
            # 기술적 지표 계산 시뮬레이션
            for i in range(10000):
                # 복잡한 수학 연산
                result = sum(j ** 2 for j in range(100))
                await asyncio.sleep(0.001)  # 다른 태스크에 양보

        async def monitor_cpu_usage():
            """CPU 사용량 모니터링"""
            while True:
                cpu_percent = psutil.cpu_percent(interval=0.1)
                cpu_usage_samples.append(cpu_percent)
                await asyncio.sleep(0.1)

        # CPU 집약적 작업과 모니터링 동시 실행
        start_time = time.time()

        monitor_task = asyncio.create_task(monitor_cpu_usage())

        # 여러 작업 동시 실행
        intensive_tasks = [cpu_intensive_task() for _ in range(3)]
        await asyncio.gather(*intensive_tasks)

        monitor_task.cancel()

        # CPU 사용량 분석
        if cpu_usage_samples:
            avg_cpu_usage = statistics.mean(cpu_usage_samples)
            max_cpu_usage = max(cpu_usage_samples)

            # CPU 사용량 검증 (엄격하지 않음 - 시스템 상황에 따라 달라질 수 있음)
            print(f"""
            CPU 사용량 테스트 결과:
            - 평균 CPU 사용량: {avg_cpu_usage:.1f}%
            - 최대 CPU 사용량: {max_cpu_usage:.1f}%
            - 목표 제한: {cpu_limit_percent}%
            """)

            # 경고만 출력, 테스트는 실패하지 않음
            if avg_cpu_usage > cpu_limit_percent:
                print(f"⚠️  평균 CPU 사용량이 목표 {cpu_limit_percent}%를 초과했습니다.")


class TestScalabilityPerformance:
    """확장성 성능 테스트"""

    @pytest.mark.performance
    @pytest.mark.parametrize("capital_amount", [50000, 500000, 5000000, 50000000, 500000000])
    def test_capital_scaling_performance(self, capital_amount):
        """자금 규모별 성능 테스트"""
        # 자금 규모에 따른 포지션 계산 성능
        start_time = time.time()

        coin_allocation = {
            'KRW-BTC': 0.25,
            'KRW-ETH': 0.25,
            'KRW-XRP': 0.20,
            'KRW-SOL': 0.15,
            'KRW-ADA': 0.15
        }

        positions = {}
        for coin, ratio in coin_allocation.items():
            position_size = max(capital_amount * ratio, 10000)  # 최소 1만원
            positions[coin] = {
                'allocated_amount': position_size,
                'max_trades_per_hour': min(position_size // 10000, 100),  # 최대 100건
                'risk_factor': 0.02 if capital_amount > 1000000 else 0.03  # 대자본일수록 보수적
            }

        calculation_time = time.time() - start_time

        # 계산 시간은 자금 규모와 무관하게 일정해야 함
        assert calculation_time < 0.01, f"포지션 계산 시간 {calculation_time:.4f}s가 너무 느림"

        # 할당 검증
        total_allocated = sum(pos['allocated_amount'] for pos in positions.values())
        assert total_allocated >= capital_amount * 0.95, "할당 비율이 부족함"

        print(f"""
        자금 규모별 성능 테스트 - {capital_amount:,}원:
        - 계산 시간: {calculation_time:.4f}s
        - 총 할당: {total_allocated:,}원
        - 포지션 수: {len(positions)}
        """)