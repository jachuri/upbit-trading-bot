"""
부하 테스트 및 스트레스 테스트

테스트 범위:
- 대량 거래 처리 능력
- 시스템 한계점 측정
- 병목 지점 식별
- 복구 능력 테스트
"""
import pytest
import asyncio
import time
import random
from unittest.mock import Mock, AsyncMock
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading
import queue
import statistics

class TestLoadTesting:
    """부하 테스트 클래스"""

    @pytest.mark.performance
    @pytest.mark.slow
    @pytest.mark.asyncio
    async def test_high_frequency_trading_load(self):
        """고빈도 거래 부하 테스트"""
        # 테스트 설정
        duration_seconds = 30
        target_trades_per_second = 10
        total_target_trades = duration_seconds * target_trades_per_second

        completed_trades = []
        failed_trades = []

        class MockHighFrequencyTrader:
            def __init__(self):
                self.active_orders = {}
                self.trade_count = 0
                self.lock = threading.Lock()

            async def execute_trade(self, trade_data):
                """고빈도 거래 실행"""
                trade_id = f"trade_{self.trade_count}"
                start_time = time.time()

                try:
                    # 주문 처리 시뮬레이션
                    await asyncio.sleep(0.01 + random.uniform(0, 0.05))  # 10-60ms

                    # 체결 확인 시뮬레이션
                    if random.random() > 0.05:  # 95% 성공률
                        end_time = time.time()
                        processing_time = end_time - start_time

                        completed_trades.append({
                            'trade_id': trade_id,
                            'coin': trade_data['coin'],
                            'processing_time': processing_time,
                            'timestamp': end_time
                        })

                        with self.lock:
                            self.trade_count += 1
                        return True
                    else:
                        raise Exception("거래 실행 실패")

                except Exception as e:
                    failed_trades.append({
                        'trade_id': trade_id,
                        'error': str(e),
                        'timestamp': time.time()
                    })
                    return False

        trader = MockHighFrequencyTrader()
        coins = ['KRW-BTC', 'KRW-ETH', 'KRW-XRP', 'KRW-SOL', 'KRW-ADA']

        # 고빈도 거래 실행
        start_time = time.time()
        tasks = []

        for i in range(total_target_trades):
            trade_data = {
                'coin': random.choice(coins),
                'side': random.choice(['bid', 'ask']),
                'amount': random.uniform(10000, 100000)
            }

            task = asyncio.create_task(trader.execute_trade(trade_data))
            tasks.append(task)

            # 일정한 간격으로 거래 생성
            if i % 10 == 0:
                await asyncio.sleep(0.1)

        await asyncio.gather(*tasks, return_exceptions=True)
        total_time = time.time() - start_time

        # 성과 분석
        success_rate = len(completed_trades) / total_target_trades
        actual_trades_per_second = len(completed_trades) / total_time
        avg_processing_time = statistics.mean([t['processing_time'] for t in completed_trades])

        # 성능 검증
        assert success_rate >= 0.90, f"성공률 {success_rate:.2%}이 90% 미만"
        assert actual_trades_per_second >= target_trades_per_second * 0.8, f"처리량이 목표의 80% 미만"

        print(f"""
        고빈도 거래 부하 테스트 결과:
        - 목표 거래 수: {total_target_trades}
        - 성공한 거래: {len(completed_trades)}
        - 실패한 거래: {len(failed_trades)}
        - 성공률: {success_rate:.2%}
        - 실제 처리량: {actual_trades_per_second:.1f} trades/s
        - 평균 처리시간: {avg_processing_time * 1000:.2f}ms
        - 총 소요시간: {total_time:.2f}s
        """)

    @pytest.mark.performance
    @pytest.mark.slow
    def test_concurrent_api_calls_stress(self):
        """동시 API 호출 스트레스 테스트"""
        max_concurrent_calls = 100
        total_calls = 500
        call_results = []

        def mock_api_call(call_id):
            """모의 API 호출"""
            start_time = time.time()

            try:
                # API 호출 시뮬레이션 (다양한 응답 시간)
                delay = random.uniform(0.05, 0.3)  # 50-300ms
                time.sleep(delay)

                # 간헐적 오류 시뮬레이션 (5% 실패률)
                if random.random() < 0.05:
                    raise Exception(f"API Error {call_id}")

                end_time = time.time()
                return {
                    'call_id': call_id,
                    'success': True,
                    'response_time': end_time - start_time,
                    'timestamp': end_time
                }

            except Exception as e:
                return {
                    'call_id': call_id,
                    'success': False,
                    'error': str(e),
                    'response_time': time.time() - start_time,
                    'timestamp': time.time()
                }

        # 동시 API 호출 실행
        start_time = time.time()

        with ThreadPoolExecutor(max_workers=max_concurrent_calls) as executor:
            future_to_id = {executor.submit(mock_api_call, i): i for i in range(total_calls)}

            for future in as_completed(future_to_id):
                result = future.result()
                call_results.append(result)

        total_time = time.time() - start_time

        # 결과 분석
        successful_calls = [r for r in call_results if r['success']]
        failed_calls = [r for r in call_results if not r['success']]

        success_rate = len(successful_calls) / len(call_results)
        avg_response_time = statistics.mean([r['response_time'] for r in successful_calls])
        calls_per_second = len(call_results) / total_time

        # 스트레스 테스트 검증
        assert success_rate >= 0.90, f"높은 부하에서 성공률 {success_rate:.2%}이 90% 미만"
        assert calls_per_second >= 50, f"처리량 {calls_per_second:.1f} calls/s이 너무 낮음"

        print(f"""
        동시 API 호출 스트레스 테스트:
        - 총 호출 수: {total_calls}
        - 최대 동시 호출: {max_concurrent_calls}
        - 성공률: {success_rate:.2%}
        - 평균 응답시간: {avg_response_time:.3f}s
        - 처리량: {calls_per_second:.1f} calls/s
        - 실패한 호출: {len(failed_calls)}
        """)

    @pytest.mark.performance
    @pytest.mark.slow
    @pytest.mark.asyncio
    async def test_websocket_message_flood(self):
        """WebSocket 메시지 폭증 테스트"""
        message_burst_size = 1000
        burst_interval = 0.1  # 100ms 간격으로 버스트
        total_bursts = 10

        processed_messages = []
        dropped_messages = []
        processing_queue = asyncio.Queue(maxsize=500)  # 큐 크기 제한

        async def message_processor():
            """메시지 처리기"""
            while True:
                try:
                    message = await asyncio.wait_for(processing_queue.get(), timeout=1.0)

                    # 메시지 처리 시뮬레이션
                    processing_start = time.time()
                    await asyncio.sleep(0.001)  # 1ms 처리시간
                    processing_time = time.time() - processing_start

                    processed_messages.append({
                        'message_id': message['id'],
                        'processing_time': processing_time,
                        'timestamp': time.time()
                    })

                    processing_queue.task_done()

                except asyncio.TimeoutError:
                    break

        async def message_generator():
            """메시지 생성기 (폭증 시뮬레이션)"""
            message_id = 0

            for burst in range(total_bursts):
                # 메시지 버스트 생성
                for i in range(message_burst_size):
                    message = {
                        'id': message_id,
                        'type': 'ticker',
                        'data': f'market_data_{message_id}',
                        'timestamp': time.time()
                    }

                    try:
                        processing_queue.put_nowait(message)
                    except asyncio.QueueFull:
                        dropped_messages.append(message)

                    message_id += 1

                # 버스트 간 대기
                await asyncio.sleep(burst_interval)

        # 메시지 처리 시작
        processor_task = asyncio.create_task(message_processor())

        # 메시지 폭증 시뮬레이션
        start_time = time.time()
        await message_generator()

        # 남은 메시지 처리 완료 대기
        await processing_queue.join()
        processor_task.cancel()

        total_time = time.time() - start_time

        # 결과 분석
        total_messages = message_burst_size * total_bursts
        processing_rate = len(processed_messages) / total_time
        drop_rate = len(dropped_messages) / total_messages

        # 메시지 폭증 처리 능력 검증
        assert drop_rate < 0.1, f"메시지 드롭률 {drop_rate:.2%}이 10% 초과"
        assert processing_rate >= 1000, f"메시지 처리량 {processing_rate:.1f} msg/s이 목표 미달"

        print(f"""
        WebSocket 메시지 폭증 테스트:
        - 총 메시지: {total_messages}
        - 처리된 메시지: {len(processed_messages)}
        - 드롭된 메시지: {len(dropped_messages)}
        - 드롭률: {drop_rate:.2%}
        - 처리량: {processing_rate:.1f} msg/s
        - 총 소요시간: {total_time:.2f}s
        """)


class TestSystemRecovery:
    """시스템 복구 능력 테스트"""

    @pytest.mark.performance
    @pytest.mark.asyncio
    async def test_recovery_after_overload(self):
        """과부하 후 복구 능력 테스트"""

        class MockSystemMonitor:
            def __init__(self):
                self.cpu_usage = 0
                self.memory_usage = 0
                self.error_count = 0
                self.overload_threshold = 80  # 80% 과부하 기준
                self.is_overloaded = False
                self.recovery_started = False

            async def simulate_overload(self):
                """시스템 과부하 시뮬레이션"""
                self.cpu_usage = 95
                self.memory_usage = 90
                self.is_overloaded = True
                print("⚠️  시스템 과부하 감지")

            async def start_recovery(self):
                """복구 프로세스 시작"""
                if not self.recovery_started:
                    self.recovery_started = True
                    print("🔄 복구 프로세스 시작")

                    # 점진적 복구 시뮬레이션
                    for i in range(10):
                        await asyncio.sleep(0.1)
                        self.cpu_usage = max(30, self.cpu_usage - 7)
                        self.memory_usage = max(40, self.memory_usage - 5)

                        if self.cpu_usage < self.overload_threshold and \
                           self.memory_usage < self.overload_threshold:
                            self.is_overloaded = False
                            print("✅ 시스템 정상화 완료")
                            break

            def get_system_status(self):
                return {
                    'cpu_usage': self.cpu_usage,
                    'memory_usage': self.memory_usage,
                    'is_overloaded': self.is_overloaded,
                    'recovery_started': self.recovery_started
                }

        monitor = MockSystemMonitor()

        # 1. 정상 상태 확인
        initial_status = monitor.get_system_status()
        assert not initial_status['is_overloaded']

        # 2. 과부하 발생
        await monitor.simulate_overload()
        overload_status = monitor.get_system_status()
        assert overload_status['is_overloaded']
        assert overload_status['cpu_usage'] > monitor.overload_threshold

        # 3. 복구 프로세스 시작
        recovery_start_time = time.time()
        await monitor.start_recovery()
        recovery_time = time.time() - recovery_start_time

        # 4. 복구 완료 확인
        final_status = monitor.get_system_status()
        assert not final_status['is_overloaded']
        assert final_status['cpu_usage'] < monitor.overload_threshold
        assert final_status['memory_usage'] < monitor.overload_threshold
        assert recovery_time < 2.0  # 2초 내 복구

        print(f"""
        시스템 복구 테스트 결과:
        - 복구 시간: {recovery_time:.2f}s
        - 복구 후 CPU: {final_status['cpu_usage']}%
        - 복구 후 메모리: {final_status['memory_usage']}%
        """)

    @pytest.mark.performance
    @pytest.mark.asyncio
    async def test_graceful_degradation(self):
        """우아한 성능 저하 테스트"""

        class MockTradingSystem:
            def __init__(self):
                self.performance_mode = 'normal'  # normal, degraded, emergency
                self.active_coins = 5
                self.update_frequency = 1.0  # seconds
                self.max_concurrent_orders = 10

            async def detect_performance_issues(self, cpu_usage, memory_usage, latency):
                """성능 이슈 감지 및 단계적 대응"""
                if cpu_usage > 90 or memory_usage > 85 or latency > 2.0:
                    # 비상 모드
                    self.performance_mode = 'emergency'
                    self.active_coins = 1  # BTC만 거래
                    self.update_frequency = 5.0  # 5초 간격
                    self.max_concurrent_orders = 1

                elif cpu_usage > 70 or memory_usage > 70 or latency > 1.0:
                    # 성능 저하 모드
                    self.performance_mode = 'degraded'
                    self.active_coins = 3  # 주요 3개 코인만
                    self.update_frequency = 2.0  # 2초 간격
                    self.max_concurrent_orders = 3

                else:
                    # 정상 모드
                    self.performance_mode = 'normal'
                    self.active_coins = 5
                    self.update_frequency = 1.0
                    self.max_concurrent_orders = 10

            def get_system_config(self):
                return {
                    'mode': self.performance_mode,
                    'active_coins': self.active_coins,
                    'update_frequency': self.update_frequency,
                    'max_concurrent_orders': self.max_concurrent_orders
                }

        system = MockTradingSystem()

        # 시나리오 1: 정상 상태
        await system.detect_performance_issues(cpu_usage=50, memory_usage=60, latency=0.3)
        config = system.get_system_config()
        assert config['mode'] == 'normal'
        assert config['active_coins'] == 5

        # 시나리오 2: 성능 저하
        await system.detect_performance_issues(cpu_usage=75, memory_usage=75, latency=1.2)
        config = system.get_system_config()
        assert config['mode'] == 'degraded'
        assert config['active_coins'] == 3
        assert config['update_frequency'] == 2.0

        # 시나리오 3: 비상 상황
        await system.detect_performance_issues(cpu_usage=95, memory_usage=90, latency=3.0)
        config = system.get_system_config()
        assert config['mode'] == 'emergency'
        assert config['active_coins'] == 1
        assert config['max_concurrent_orders'] == 1

        # 시나리오 4: 복구
        await system.detect_performance_issues(cpu_usage=40, memory_usage=50, latency=0.4)
        config = system.get_system_config()
        assert config['mode'] == 'normal'
        assert config['active_coins'] == 5

        print(f"""
        우아한 성능 저하 테스트 완료:
        - 정상 → 저하 → 비상 → 복구 시나리오 검증
        - 최종 상태: {config['mode']}
        - 활성 코인: {config['active_coins']}개
        """)


class TestBottleneckIdentification:
    """병목 지점 식별 테스트"""

    @pytest.mark.performance
    def test_identify_processing_bottlenecks(self):
        """처리 병목 지점 식별"""

        processing_times = {
            'market_data_fetch': [],
            'technical_analysis': [],
            'signal_generation': [],
            'order_validation': [],
            'order_execution': []
        }

        def mock_processing_pipeline():
            """처리 파이프라인 시뮬레이션"""

            # 1. 시장 데이터 수집
            start = time.time()
            time.sleep(0.02)  # 20ms
            processing_times['market_data_fetch'].append(time.time() - start)

            # 2. 기술적 분석 (가장 무거운 작업)
            start = time.time()
            time.sleep(0.15)  # 150ms - 병목!
            processing_times['technical_analysis'].append(time.time() - start)

            # 3. 신호 생성
            start = time.time()
            time.sleep(0.03)  # 30ms
            processing_times['signal_generation'].append(time.time() - start)

            # 4. 주문 검증
            start = time.time()
            time.sleep(0.01)  # 10ms
            processing_times['order_validation'].append(time.time() - start)

            # 5. 주문 실행
            start = time.time()
            time.sleep(0.08)  # 80ms
            processing_times['order_execution'].append(time.time() - start)

        # 100번 실행하여 평균 시간 측정
        for _ in range(100):
            mock_processing_pipeline()

        # 각 단계별 평균 처리 시간 계산
        avg_times = {}
        for stage, times in processing_times.items():
            avg_times[stage] = statistics.mean(times) * 1000  # ms로 변환

        # 병목 지점 식별 (가장 느린 단계)
        bottleneck_stage = max(avg_times, key=avg_times.get)
        bottleneck_time = avg_times[bottleneck_stage]

        total_avg_time = sum(avg_times.values())
        bottleneck_percentage = (bottleneck_time / total_avg_time) * 100

        print(f"""
        처리 단계별 성능 분석:
        - 시장 데이터 수집: {avg_times['market_data_fetch']:.1f}ms
        - 기술적 분석: {avg_times['technical_analysis']:.1f}ms
        - 신호 생성: {avg_times['signal_generation']:.1f}ms
        - 주문 검증: {avg_times['order_validation']:.1f}ms
        - 주문 실행: {avg_times['order_execution']:.1f}ms

        🔍 병목 지점: {bottleneck_stage}
        🕐 병목 시간: {bottleneck_time:.1f}ms ({bottleneck_percentage:.1f}% 비중)
        📊 전체 처리시간: {total_avg_time:.1f}ms
        """)

        # 병목 지점이 예상과 일치하는지 확인
        assert bottleneck_stage == 'technical_analysis'
        assert bottleneck_percentage > 40  # 전체 시간의 40% 이상 차지