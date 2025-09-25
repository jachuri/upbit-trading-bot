"""
성능 측정 유틸리티
"""
import time
import asyncio
from functools import wraps
from typing import Callable, Any
from datetime import datetime
from loguru import logger


def measure_time(func_name: str = None):
    """함수 실행 시간 측정 데코레이터"""
    def decorator(func: Callable) -> Callable:
        name = func_name or func.__name__

        @wraps(func)
        async def async_wrapper(*args, **kwargs) -> Any:
            start_time = time.perf_counter()
            try:
                result = await func(*args, **kwargs)
                return result
            finally:
                execution_time = time.perf_counter() - start_time
                logger.debug(f"{name} 실행 시간: {execution_time:.4f}초")

        @wraps(func)
        def sync_wrapper(*args, **kwargs) -> Any:
            start_time = time.perf_counter()
            try:
                result = func(*args, **kwargs)
                return result
            finally:
                execution_time = time.perf_counter() - start_time
                logger.debug(f"{name} 실행 시간: {execution_time:.4f}초")

        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator


class PerformanceMonitor:
    """성능 모니터링 클래스"""

    def __init__(self):
        self.metrics = {}
        self.start_times = {}

    def start_timer(self, name: str):
        """타이머 시작"""
        self.start_times[name] = time.perf_counter()

    def end_timer(self, name: str) -> float:
        """타이머 종료 및 시간 반환"""
        if name not in self.start_times:
            logger.warning(f"타이머 '{name}'가 시작되지 않았습니다")
            return 0.0

        elapsed = time.perf_counter() - self.start_times[name]

        if name not in self.metrics:
            self.metrics[name] = []

        self.metrics[name].append({
            'duration': elapsed,
            'timestamp': datetime.now()
        })

        del self.start_times[name]
        return elapsed

    def get_average_time(self, name: str, last_n: int = None) -> float:
        """평균 실행 시간 계산"""
        if name not in self.metrics or not self.metrics[name]:
            return 0.0

        data = self.metrics[name]
        if last_n:
            data = data[-last_n:]

        return sum(item['duration'] for item in data) / len(data)

    def get_stats(self, name: str = None) -> dict:
        """성능 통계 반환"""
        if name:
            if name not in self.metrics:
                return {}

            data = [item['duration'] for item in self.metrics[name]]
            return {
                'count': len(data),
                'average': sum(data) / len(data) if data else 0,
                'min': min(data) if data else 0,
                'max': max(data) if data else 0,
                'recent_avg': sum(data[-10:]) / min(len(data), 10) if data else 0
            }
        else:
            stats = {}
            for metric_name in self.metrics:
                stats[metric_name] = self.get_stats(metric_name)
            return stats

    def clear_metrics(self, name: str = None):
        """메트릭 초기화"""
        if name:
            if name in self.metrics:
                del self.metrics[name]
        else:
            self.metrics.clear()


# 글로벌 성능 모니터
performance_monitor = PerformanceMonitor()


class AsyncTimer:
    """비동기 컨텍스트 매니저 타이머"""

    def __init__(self, name: str, log_result: bool = True):
        self.name = name
        self.log_result = log_result
        self.start_time = None
        self.duration = None

    async def __aenter__(self):
        self.start_time = time.perf_counter()
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        self.duration = time.perf_counter() - self.start_time

        if self.log_result:
            logger.debug(f"{self.name} 완료: {self.duration:.4f}초")

        # 성능 모니터에 기록
        performance_monitor.metrics.setdefault(self.name, []).append({
            'duration': self.duration,
            'timestamp': datetime.now()
        })


def rate_limit(calls_per_second: float):
    """비율 제한 데코레이터"""
    min_interval = 1.0 / calls_per_second
    last_called = [0.0]

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        async def async_wrapper(*args, **kwargs):
            elapsed = time.perf_counter() - last_called[0]
            if elapsed < min_interval:
                await asyncio.sleep(min_interval - elapsed)

            last_called[0] = time.perf_counter()
            return await func(*args, **kwargs)

        @wraps(func)
        def sync_wrapper(*args, **kwargs):
            elapsed = time.perf_counter() - last_called[0]
            if elapsed < min_interval:
                time.sleep(min_interval - elapsed)

            last_called[0] = time.perf_counter()
            return func(*args, **kwargs)

        return async_wrapper if asyncio.iscoroutinefunction(func) else sync_wrapper
    return decorator