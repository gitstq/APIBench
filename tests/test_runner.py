"""
测试执行引擎的单元测试。

测试并发执行、超时处理、按请求数/持续时间运行等。
"""

import json
import os
import sys
import time
import unittest
from http.server import HTTPServer, BaseHTTPRequestHandler
from threading import Thread
from unittest.mock import MagicMock, patch

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from apibench.http_client import RequestResult
from apibench.runner import BenchmarkRunner
from apibench.stats import StatsCollector
from apibench.tui import SimpleTUI


class _TestHTTPRequestHandler(BaseHTTPRequestHandler):
    """用于测试的简单HTTP服务器处理器。"""

    def do_GET(self):
        if self.path == '/slow':
            time.sleep(0.5)
        elif self.path == '/error':
            self.send_response(500)
            self.end_headers()
            self.wfile.write(b'Internal Server Error')
            return
        elif self.path == '/notfound':
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b'Not Found')
            return

        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        response = json.dumps({'status': 'ok', 'path': self.path}).encode()
        self.wfile.write(response)

    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length) if content_length > 0 else b''
        self.send_response(201)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        response = json.dumps({'status': 'created', 'received': len(body)}).encode()
        self.wfile.write(response)

    def log_message(self, format, *args):
        """抑制服务器日志输出。"""
        pass


def _start_test_server(port=18765):
    """启动测试HTTP服务器。"""
    server = HTTPServer(('127.0.0.1', port), _TestHTTPRequestHandler)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    time.sleep(0.2)  # 等待服务器启动
    return server


class TestBenchmarkRunner(unittest.TestCase):
    """BenchmarkRunner测试类。"""

    @classmethod
    def setUpClass(cls):
        """启动测试服务器。"""
        cls.server = _start_test_server()
        cls.base_url = 'http://127.0.0.1:18765'

    @classmethod
    def tearDownClass(cls):
        """关闭测试服务器。"""
        cls.server.shutdown()

    def test_run_by_requests(self):
        """测试按请求数运行。"""
        runner = BenchmarkRunner(tui=SimpleTUI())
        stats = runner.run(
            url=f'{self.base_url}/test',
            method='GET',
            concurrency=2,
            requests=20,
            timeout=5,
        )

        self.assertEqual(stats.total_requests, 20)
        self.assertGreater(stats.successful_requests, 0)
        self.assertEqual(stats.failed_requests, 0)
        self.assertEqual(stats.success_rate, 100.0)
        self.assertGreater(stats.requests_per_second, 0)
        self.assertGreater(stats.mean_response_time, 0)

    def test_run_by_duration(self):
        """测试按持续时间运行。"""
        runner = BenchmarkRunner(tui=SimpleTUI())
        stats = runner.run(
            url=f'{self.base_url}/test',
            method='GET',
            concurrency=2,
            duration=2,
            timeout=5,
        )

        self.assertGreater(stats.total_requests, 0)
        self.assertGreater(stats.successful_requests, 0)
        self.assertGreater(stats.requests_per_second, 0)

    def test_run_with_warmup(self):
        """测试带预热的运行。"""
        runner = BenchmarkRunner(tui=SimpleTUI())
        stats = runner.run(
            url=f'{self.base_url}/test',
            method='GET',
            concurrency=2,
            requests=10,
            warmup=3,
            timeout=5,
        )

        self.assertEqual(stats.total_requests, 10)
        self.assertEqual(stats.successful_requests, 10)

    def test_run_post_request(self):
        """测试POST请求。"""
        runner = BenchmarkRunner(tui=SimpleTUI())
        stats = runner.run(
            url=f'{self.base_url}/submit',
            method='POST',
            body='{"test": true}',
            concurrency=1,
            requests=5,
            timeout=5,
        )

        self.assertEqual(stats.total_requests, 5)
        self.assertGreater(stats.successful_requests, 0)

    def test_run_with_error_status(self):
        """测试包含错误状态码的请求。"""
        runner = BenchmarkRunner(tui=SimpleTUI())
        stats = runner.run(
            url=f'{self.base_url}/error',
            method='GET',
            concurrency=1,
            requests=5,
            timeout=5,
        )

        self.assertEqual(stats.total_requests, 5)
        # 500错误仍然算成功请求（有响应）
        self.assertEqual(stats.successful_requests, 5)
        self.assertIn(500, stats.status_code_distribution)

    def test_run_with_not_found(self):
        """测试404响应。"""
        runner = BenchmarkRunner(tui=SimpleTUI())
        stats = runner.run(
            url=f'{self.base_url}/notfound',
            method='GET',
            concurrency=1,
            requests=5,
            timeout=5,
        )

        self.assertEqual(stats.total_requests, 5)
        self.assertIn(404, stats.status_code_distribution)

    def test_run_with_timeout(self):
        """测试超时处理。"""
        runner = BenchmarkRunner(tui=SimpleTUI())
        stats = runner.run(
            url=f'{self.base_url}/slow',
            method='GET',
            concurrency=1,
            requests=3,
            timeout=1,  # 1秒超时，但服务器需要0.5秒
        )

        # 0.5秒 < 1秒超时，应该成功
        self.assertGreater(stats.successful_requests, 0)

    def test_invalid_url(self):
        """测试无效URL。"""
        runner = BenchmarkRunner(tui=SimpleTUI())
        with self.assertRaises(ValueError):
            runner.run(url='', concurrency=1, requests=1)

    def test_no_requests_or_duration(self):
        """测试未指定请求数或持续时间。"""
        runner = BenchmarkRunner(tui=SimpleTUI())
        with self.assertRaises(ValueError):
            runner.run(url='http://example.com', concurrency=1)

    def test_stop_benchmark(self):
        """测试停止正在运行的测试。"""
        runner = BenchmarkRunner(tui=SimpleTUI())

        # 在另一个线程中启动长时间运行的测试
        def run_long():
            runner.run(
                url=f'{self.base_url}/test',
                method='GET',
                concurrency=1,
                duration=30,
                timeout=5,
            )

        thread = Thread(target=run_long)
        thread.start()

        time.sleep(1)
        runner.stop()  # 停止测试
        thread.join(timeout=5)

        # 测试应该已经停止
        self.assertFalse(thread.is_alive())


class TestStatsCollectorIntegration(unittest.TestCase):
    """StatsCollector与Runner集成测试。"""

    @classmethod
    def setUpClass(cls):
        """启动测试服务器。"""
        cls.server = _start_test_server(port=18766)
        cls.base_url = 'http://127.0.0.1:18766'

    @classmethod
    def tearDownClass(cls):
        """关闭测试服务器。"""
        cls.server.shutdown()

    def test_concurrent_results_collection(self):
        """测试并发结果收集的线程安全性。"""
        collector = StatsCollector()
        collector.start()

        # 模拟并发添加结果
        import threading
        threads = []
        for _ in range(10):
            t = threading.Thread(target=lambda: [
                collector.add_result(RequestResult(
                    success=True, status_code=200,
                    response_time=0.01, response_size=100,
                    timestamp=time.time(), url='http://test',
                    method='GET',
                )) for _ in range(100)
            ])
            threads.append(t)
            t.start()

        for t in threads:
            t.join()

        collector.stop()
        stats = collector.compute()

        self.assertEqual(stats.total_requests, 1000)
        self.assertEqual(stats.successful_requests, 1000)
        self.assertEqual(stats.success_rate, 100.0)


if __name__ == '__main__':
    unittest.main()
