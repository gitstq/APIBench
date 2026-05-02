"""
测试执行引擎

使用concurrent.futures.ThreadPoolExecutor实现并发基准测试。
支持按请求数量或持续时间两种模式，以及预热和逐步加压。
"""

import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Any, Callable, Dict, List, Optional

from .http_client import HTTPClient, RequestResult
from .stats import StatsCollector, StatsResult
from .tui import TUI, get_tui


class BenchmarkRunner:
    """
    基准测试执行引擎。

    支持多种运行模式：
    - 按请求数量运行
    - 按持续时间运行
    - 预热阶段
    - 逐步加压（ramp-up）

    用法:
        runner = BenchmarkRunner()
        result = runner.run(
            url='https://example.com',
            concurrency=10,
            requests=100,
        )
    """

    def __init__(
        self,
        tui: Optional[TUI] = None,
        progress_callback: Optional[Callable[[Dict[str, Any]], None]] = None,
    ):
        """
        初始化测试执行引擎。

        Args:
            tui: TUI实例（用于实时显示）
            progress_callback: 进度回调函数
        """
        self._tui = tui or get_tui()
        self._progress_callback = progress_callback
        self._stop_event = threading.Event()

    def stop(self) -> None:
        """停止正在运行的测试。"""
        self._stop_event.set()

    def run(
        self,
        url: str,
        method: str = 'GET',
        concurrency: int = 1,
        requests: Optional[int] = None,
        duration: Optional[float] = None,
        headers: Optional[Dict[str, str]] = None,
        body: Optional[str] = None,
        timeout: float = 30.0,
        warmup: int = 0,
        ramp_up: int = 0,
        ssl_verify: bool = True,
    ) -> StatsResult:
        """
        运行基准测试。

        Args:
            url: 目标URL
            method: HTTP方法
            concurrency: 并发数
            requests: 总请求数（与duration二选一）
            duration: 持续时间秒数（与requests二选一）
            headers: 自定义请求头
            body: 请求体
            timeout: 超时时间
            warmup: 预热请求数
            ramp_up: 逐步加压时间（秒）
            ssl_verify: 是否验证SSL

        Returns:
            StatsResult统计结果

        Raises:
            ValueError: 参数不合法
        """
        # 参数验证
        if not url:
            raise ValueError("URL不能为空")

        if requests is None and duration is None:
            raise ValueError("必须指定requests或duration")

        if requests is not None and requests < 1:
            raise ValueError("requests必须大于0")

        if duration is not None and duration < 1:
            raise ValueError("duration必须大于0")

        if concurrency < 1:
            raise ValueError("concurrency必须大于0")

        # 重置停止事件
        self._stop_event.clear()

        # 创建HTTP客户端
        client = HTTPClient(
            timeout=timeout,
            headers=headers,
            ssl_verify=ssl_verify,
        )

        # 创建统计收集器
        collector = StatsCollector()

        self._tui.start_benchmark(url, method, concurrency, requests, duration)

        # 预热阶段
        if warmup > 0:
            self._run_warmup(client, url, method, body, warmup, concurrency)

        # 正式测试
        collector.start()

        if requests is not None:
            result = self._run_by_requests(
                client, url, method, body, concurrency, requests, ramp_up, collector
            )
        else:
            result = self._run_by_duration(
                client, url, method, body, concurrency, duration, ramp_up, collector  # type: ignore
            )

        collector.stop()

        self._tui.finish_benchmark()

        return result

    def _run_warmup(
        self,
        client: HTTPClient,
        url: str,
        method: str,
        body: Optional[str],
        warmup_count: int,
        concurrency: int,
    ) -> None:
        """
        执行预热阶段。

        Args:
            client: HTTP客户端
            url: 目标URL
            method: HTTP方法
            body: 请求体
            warmup_count: 预热请求数
            concurrency: 并发数
        """
        self._tui.show_warmup(warmup_count)

        actual_count = min(warmup_count, concurrency)
        with ThreadPoolExecutor(max_workers=actual_count) as executor:
            futures = []
            for _ in range(actual_count):
                future = executor.submit(client.request, method, url, body=body)
                futures.append(future)
            for future in as_completed(futures):
                try:
                    future.result()
                except Exception:
                    pass

        self._tui.show_warmup_done()

    def _run_by_requests(
        self,
        client: HTTPClient,
        url: str,
        method: str,
        body: Optional[str],
        concurrency: int,
        total_requests: int,
        ramp_up: int,
        collector: StatsCollector,
    ) -> StatsResult:
        """
        按请求数量运行测试。

        Args:
            client: HTTP客户端
            url: 目标URL
            method: HTTP方法
            body: 请求体
            concurrency: 并发数
            total_requests: 总请求数
            ramp_up: 逐步加压时间（秒）
            collector: 统计收集器

        Returns:
            StatsResult统计结果
        """
        request_counter = {'value': 0}
        lock = threading.Lock()

        def make_request() -> Optional[RequestResult]:
            """执行单个请求。"""
            if self._stop_event.is_set():
                return None

            with lock:
                if request_counter['value'] >= total_requests:
                    return None
                request_counter['value'] += 1

            return client.request(method, url, body=body)

        start_time = time.time()
        ramp_up_end = start_time + ramp_up

        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            while request_counter['value'] < total_requests and not self._stop_event.is_set():
                # 计算当前应该使用的并发数（ramp-up阶段）
                if ramp_up > 0 and time.time() < ramp_up_end:
                    elapsed = time.time() - start_time
                    current_concurrency = max(1, int(concurrency * (elapsed / ramp_up)))
                else:
                    current_concurrency = concurrency

                # 提交任务
                remaining = total_requests - request_counter['value']
                batch_size = min(current_concurrency, remaining)

                futures = []
                for _ in range(batch_size):
                    future = executor.submit(make_request)
                    futures.append(future)

                # 等待这批任务完成
                for future in as_completed(futures):
                    if self._stop_event.is_set():
                        break
                    try:
                        result = future.result()
                        if result is not None:
                            collector.add_result(result)
                    except Exception:
                        pass

                # 更新进度
                self._update_progress(collector, total_requests, start_time)

                # 如果还有剩余请求，短暂休眠避免忙等待
                if request_counter['value'] < total_requests and not self._stop_event.is_set():
                    time.sleep(0.001)

        return collector.compute()

    def _run_by_duration(
        self,
        client: HTTPClient,
        url: str,
        method: str,
        body: Optional[str],
        concurrency: int,
        duration: float,
        ramp_up: int,
        collector: StatsCollector,
    ) -> StatsResult:
        """
        按持续时间运行测试。

        Args:
            client: HTTP客户端
            url: 目标URL
            method: HTTP方法
            body: 请求体
            concurrency: 并发数
            duration: 持续时间（秒）
            ramp_up: 逐步加压时间（秒）
            collector: 统计收集器

        Returns:
            StatsResult统计结果
        """
        start_time = time.time()
        end_time = start_time + duration
        ramp_up_end = start_time + ramp_up

        def continuous_request() -> None:
            """持续发送请求直到时间结束。"""
            while not self._stop_event.is_set():
                if time.time() >= end_time:
                    break

                result = client.request(method, url, body=body)
                collector.add_result(result)

                # 更新进度
                self._update_progress(collector, None, start_time, end_time)

        with ThreadPoolExecutor(max_workers=concurrency) as executor:
            # 逐步加压
            if ramp_up > 0:
                workers_to_add = concurrency
                add_interval = ramp_up / max(workers_to_add, 1)
                added = 0

                while added < workers_to_add and not self._stop_event.is_set():
                    if time.time() >= end_time:
                        break

                    executor.submit(continuous_request)
                    added += 1

                    if added < workers_to_add:
                        time.sleep(add_interval)
            else:
                # 直接启动所有worker
                futures = []
                for _ in range(concurrency):
                    future = executor.submit(continuous_request)
                    futures.append(future)

        return collector.compute()

    def _update_progress(
        self,
        collector: StatsCollector,
        total: Optional[int] = None,
        start_time: float = 0.0,
        end_time: Optional[float] = None,
    ) -> None:
        """
        更新进度显示。

        Args:
            collector: 统计收集器
            total: 总请求数（按请求数模式）
            start_time: 开始时间
            end_time: 结束时间（按持续时间模式）
        """
        current_count = collector.count
        elapsed = time.time() - start_time

        progress_info = {
            'completed': current_count,
            'elapsed': elapsed,
            'rps': current_count / elapsed if elapsed > 0 else 0,
        }

        if total is not None:
            progress_info['total'] = total
            progress_info['progress'] = current_count / total * 100
        elif end_time is not None:
            progress_info['total_time'] = end_time - start_time
            progress_info['progress'] = min(100, elapsed / (end_time - start_time) * 100)

        self._tui.update_progress(progress_info)

        if self._progress_callback:
            self._progress_callback(progress_info)

    def run_from_config(self, config: Any) -> Dict[str, StatsResult]:
        """
        从配置对象运行多endpoint基准测试。

        Args:
            config: Config配置对象

        Returns:
            各endpoint的测试结果字典
        """
        results = {}

        for i in range(len(config.endpoints)):
            ep_config = config.get_endpoint_config(i)
            ep_name = ep_config.get('name', f"Endpoint {i + 1}")

            self._tui.show_endpoint_start(ep_name, i + 1, len(config.endpoints))

            stats = self.run(
                url=ep_config['url'],
                method=ep_config.get('method', 'GET'),
                concurrency=ep_config.get('concurrency', 1),
                requests=ep_config.get('requests'),
                duration=ep_config.get('duration'),
                headers=ep_config.get('headers'),
                body=ep_config.get('body'),
                timeout=ep_config.get('timeout', 30),
                warmup=ep_config.get('warmup', 0),
                ramp_up=ep_config.get('ramp_up', 0),
            )

            results[ep_name] = stats

        return results
