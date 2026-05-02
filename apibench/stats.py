"""
统计分析模块

提供基准测试结果的统计分析功能，包括响应时间分布、
吞吐量计算、状态码统计等。
"""

import math
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class StatsResult:
    """
    统计分析结果。

    Attributes:
        total_requests: 总请求数
        successful_requests: 成功请求数
        failed_requests: 失败请求数
        success_rate: 成功率（0-100）
        total_time: 总测试时间（秒）
        requests_per_second: 每秒请求数（吞吐量）
        response_times: 所有响应时间列表
        min_response_time: 最小响应时间
        max_response_time: 最大响应时间
        mean_response_time: 平均响应时间
        median_response_time: 中位数响应时间
        p95_response_time: P95响应时间
        p99_response_time: P99响应时间
        std_dev: 响应时间标准差
        status_code_distribution: 状态码分布
        errors: 错误分类统计
        time_series: 时间序列数据（每秒请求数）
        total_bytes: 总响应字节数
        bytes_per_second: 每秒传输字节数
    """
    total_requests: int = 0
    successful_requests: int = 0
    failed_requests: int = 0
    success_rate: float = 0.0
    total_time: float = 0.0
    requests_per_second: float = 0.0

    response_times: List[float] = field(default_factory=list)
    min_response_time: float = 0.0
    max_response_time: float = 0.0
    mean_response_time: float = 0.0
    median_response_time: float = 0.0
    p95_response_time: float = 0.0
    p99_response_time: float = 0.0
    std_dev: float = 0.0

    status_code_distribution: Dict[int, int] = field(default_factory=dict)
    errors: Dict[str, int] = field(default_factory=dict)
    time_series: Dict[int, int] = field(default_factory=dict)

    total_bytes: int = 0
    bytes_per_second: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            'total_requests': self.total_requests,
            'successful_requests': self.successful_requests,
            'failed_requests': self.failed_requests,
            'success_rate': round(self.success_rate, 2),
            'total_time': round(self.total_time, 3),
            'requests_per_second': round(self.requests_per_second, 2),
            'response_time': {
                'min': round(self.min_response_time, 4),
                'max': round(self.max_response_time, 4),
                'mean': round(self.mean_response_time, 4),
                'median': round(self.median_response_time, 4),
                'p95': round(self.p95_response_time, 4),
                'p99': round(self.p99_response_time, 4),
                'std_dev': round(self.std_dev, 4),
            },
            'status_codes': {str(k): v for k, v in self.status_code_distribution.items()},
            'errors': self.errors,
            'time_series': {str(k): v for k, v in sorted(self.time_series.items())},
            'total_bytes': self.total_bytes,
            'bytes_per_second': round(self.bytes_per_second, 2),
        }


class StatsCollector:
    """
    统计数据收集器。

    线程安全地收集请求结果，并计算统计指标。

    用法:
        collector = StatsCollector()
        collector.add_result(result)
        stats = collector.compute()
    """

    def __init__(self):
        """初始化统计收集器。"""
        self._response_times: List[float] = []
        self._status_codes: Dict[int, int] = defaultdict(int)
        self._errors: Dict[str, int] = defaultdict(int)
        self._time_series: Dict[int, int] = defaultdict(int)
        self._total_bytes: int = 0
        self._successful: int = 0
        self._failed: int = 0
        self._start_time: float = 0.0
        self._end_time: float = 0.0
        self._started: bool = False

    def start(self) -> None:
        """标记测试开始时间。"""
        import time
        self._start_time = time.time()
        self._started = True

    def stop(self) -> None:
        """标记测试结束时间。"""
        import time
        self._end_time = time.time()

    def add_result(self, result: Any) -> None:
        """
        添加一个请求结果。

        Args:
            result: RequestResult对象，需包含以下属性：
                   - success: bool
                   - status_code: int
                   - response_time: float
                   - response_size: int
                   - error: str
                   - timestamp: float
        """
        self._response_times.append(result.response_time)
        self._total_bytes += result.response_size

        if result.success:
            self._successful += 1
            if result.status_code:
                self._status_codes[result.status_code] += 1
        else:
            self._failed += 1
            # 对错误信息分类
            error_key = self._classify_error(result.error)
            self._errors[error_key] += 1

        # 时间序列（按秒统计）
        if result.timestamp > 0:
            second = int(result.timestamp - self._start_time)
            if second < 0:
                second = 0
            self._time_series[second] += 1

    def _classify_error(self, error: str) -> str:
        """
        对错误信息进行分类。

        Args:
            error: 错误信息

        Returns:
            错误分类
        """
        error_lower = error.lower()
        if 'timeout' in error_lower or 'timed out' in error_lower or '超时' in error:
            return 'Timeout'
        elif 'connection refused' in error_lower:
            return 'Connection Refused'
        elif 'connection' in error_lower or 'url error' in error_lower:
            return 'Connection Error'
        elif 'ssl' in error_lower or 'certificate' in error_lower:
            return 'SSL Error'
        elif 'dns' in error_lower or 'resolve' in error_lower or '解析' in error:
            return 'DNS Error'
        elif 'too many' in error_lower or '429' in error:
            return 'Rate Limited'
        else:
            return 'Other Error'

    def compute(self) -> StatsResult:
        """
        计算统计数据。

        Returns:
            StatsResult统计结果
        """
        total = len(self._response_times)
        if total == 0:
            return StatsResult()

        total_time = self._end_time - self._start_time
        if total_time <= 0:
            total_time = 0.001  # 避免除零

        # 排序响应时间用于百分位计算
        sorted_times = sorted(self._response_times)

        result = StatsResult(
            total_requests=total,
            successful_requests=self._successful,
            failed_requests=self._failed,
            success_rate=(self._successful / total) * 100,
            total_time=total_time,
            requests_per_second=total / total_time,
            response_times=self._response_times,
            min_response_time=sorted_times[0],
            max_response_time=sorted_times[-1],
            mean_response_time=sum(self._response_times) / total,
            median_response_time=self._percentile(sorted_times, 50),
            p95_response_time=self._percentile(sorted_times, 95),
            p99_response_time=self._percentile(sorted_times, 99),
            std_dev=self._standard_deviation(self._response_times),
            status_code_distribution=dict(self._status_codes),
            errors=dict(self._errors),
            time_series=dict(self._time_series),
            total_bytes=self._total_bytes,
            bytes_per_second=self._total_bytes / total_time,
        )

        return result

    @staticmethod
    def _percentile(sorted_data: List[float], percent: float) -> float:
        """
        计算百分位数。

        使用线性插值方法。

        Args:
            sorted_data: 已排序的数据
            percent: 百分位（0-100）

        Returns:
            百分位数值
        """
        if not sorted_data:
            return 0.0

        n = len(sorted_data)
        if n == 1:
            return sorted_data[0]

        # 计算索引
        k = (percent / 100.0) * (n - 1)
        f = math.floor(k)
        c = math.ceil(k)

        if f == c:
            return sorted_data[int(k)]

        # 线性插值
        d0 = sorted_data[int(f)] * (c - k)
        d1 = sorted_data[int(c)] * (k - f)
        return d0 + d1

    @staticmethod
    def _standard_deviation(data: List[float]) -> float:
        """
        计算标准差。

        Args:
            data: 数据列表

        Returns:
            标准差
        """
        if not data:
            return 0.0

        n = len(data)
        mean = sum(data) / n

        if n == 1:
            return 0.0

        variance = sum((x - mean) ** 2 for x in data) / (n - 1)
        return math.sqrt(variance)

    @property
    def count(self) -> int:
        """当前已收集的结果数量。"""
        return len(self._response_times)
