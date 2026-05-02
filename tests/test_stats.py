"""
统计分析模块的单元测试。

测试统计计算的准确性，包括百分位数、标准差、吞吐量等。
"""

import math
import os
import sys
import time
import unittest

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from apibench.http_client import RequestResult
from apibench.stats import StatsCollector, StatsResult


class TestStatsCollector(unittest.TestCase):
    """StatsCollector测试类。"""

    def test_empty_collector(self):
        """测试空收集器。"""
        collector = StatsCollector()
        stats = collector.compute()

        self.assertEqual(stats.total_requests, 0)
        self.assertEqual(stats.successful_requests, 0)
        self.assertEqual(stats.failed_requests, 0)
        self.assertEqual(stats.success_rate, 0.0)
        self.assertEqual(stats.requests_per_second, 0.0)

    def test_single_request(self):
        """测试单个请求的统计。"""
        collector = StatsCollector()
        collector.start()

        collector.add_result(RequestResult(
            success=True, status_code=200,
            response_time=0.1, response_size=1000,
            timestamp=collector._start_time + 0.1,
            url='http://test', method='GET',
        ))

        collector.stop()
        stats = collector.compute()

        self.assertEqual(stats.total_requests, 1)
        self.assertEqual(stats.successful_requests, 1)
        self.assertEqual(stats.failed_requests, 0)
        self.assertEqual(stats.success_rate, 100.0)
        self.assertEqual(stats.min_response_time, 0.1)
        self.assertEqual(stats.max_response_time, 0.1)
        self.assertEqual(stats.mean_response_time, 0.1)
        self.assertEqual(stats.median_response_time, 0.1)
        self.assertEqual(stats.total_bytes, 1000)

    def test_multiple_requests(self):
        """测试多个请求的统计。"""
        collector = StatsCollector()
        collector.start()

        response_times = [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10]

        for i, rt in enumerate(response_times):
            collector.add_result(RequestResult(
                success=True, status_code=200,
                response_time=rt, response_size=100,
                timestamp=collector._start_time + i * 0.1,
                url='http://test', method='GET',
            ))

        collector.stop()
        stats = collector.compute()

        self.assertEqual(stats.total_requests, 10)
        self.assertEqual(stats.successful_requests, 10)
        self.assertEqual(stats.failed_requests, 0)
        self.assertEqual(stats.success_rate, 100.0)
        self.assertEqual(stats.min_response_time, 0.01)
        self.assertEqual(stats.max_response_time, 0.10)
        self.assertAlmostEqual(stats.mean_response_time, 0.055, places=4)
        self.assertEqual(stats.total_bytes, 1000)

    def test_mixed_success_failure(self):
        """测试混合成功和失败的请求。"""
        collector = StatsCollector()
        collector.start()

        # 8个成功
        for i in range(8):
            collector.add_result(RequestResult(
                success=True, status_code=200,
                response_time=0.01, response_size=100,
                timestamp=collector._start_time + i * 0.1,
                url='http://test', method='GET',
            ))

        # 2个失败
        for i in range(2):
            collector.add_result(RequestResult(
                success=False, status_code=0,
                response_time=0.05, response_size=0,
                error='Connection refused',
                timestamp=collector._start_time + (8 + i) * 0.1,
                url='http://test', method='GET',
            ))

        collector.stop()
        stats = collector.compute()

        self.assertEqual(stats.total_requests, 10)
        self.assertEqual(stats.successful_requests, 8)
        self.assertEqual(stats.failed_requests, 2)
        self.assertAlmostEqual(stats.success_rate, 80.0, places=1)
        self.assertIn('Connection Refused', stats.errors)
        self.assertEqual(stats.errors['Connection Refused'], 2)

    def test_percentile_calculation(self):
        """测试百分位数计算。"""
        collector = StatsCollector()

        # 创建100个请求，响应时间从1ms到100ms
        collector.start()
        for i in range(1, 101):
            collector.add_result(RequestResult(
                success=True, status_code=200,
                response_time=float(i) / 1000,  # 1ms到100ms
                response_size=100,
                timestamp=collector._start_time + i * 0.001,
                url='http://test', method='GET',
            ))
        collector.stop()

        stats = collector.compute()

        # P50应该接近50ms
        self.assertAlmostEqual(stats.median_response_time, 0.050, places=2)
        # P95应该接近95ms
        self.assertAlmostEqual(stats.p95_response_time, 0.095, places=2)
        # P99应该接近99ms
        self.assertAlmostEqual(stats.p99_response_time, 0.099, places=2)

    def test_standard_deviation(self):
        """测试标准差计算。"""
        collector = StatsCollector()
        collector.start()

        # 添加一组已知标准差的数据
        data = [10.0, 20.0, 30.0, 40.0, 50.0]
        for i, val in enumerate(data):
            collector.add_result(RequestResult(
                success=True, status_code=200,
                response_time=val / 1000,
                response_size=100,
                timestamp=collector._start_time + i * 0.1,
                url='http://test', method='GET',
            ))

        collector.stop()
        stats = collector.compute()

        # 手动计算标准差
        mean = sum(data) / len(data)
        variance = sum((x - mean) ** 2 for x in data) / (len(data) - 1)
        expected_std = math.sqrt(variance) / 1000  # 转换为秒

        self.assertAlmostEqual(stats.std_dev, expected_std, places=4)

    def test_status_code_distribution(self):
        """测试状态码分布统计。"""
        collector = StatsCollector()
        collector.start()

        status_codes = [200, 200, 200, 201, 404, 500]
        for i, code in enumerate(status_codes):
            collector.add_result(RequestResult(
                success=True, status_code=code,
                response_time=0.01, response_size=100,
                timestamp=collector._start_time + i * 0.1,
                url='http://test', method='GET',
            ))

        collector.stop()
        stats = collector.compute()

        self.assertEqual(stats.status_code_distribution[200], 3)
        self.assertEqual(stats.status_code_distribution[201], 1)
        self.assertEqual(stats.status_code_distribution[404], 1)
        self.assertEqual(stats.status_code_distribution[500], 1)

    def test_time_series(self):
        """测试时间序列统计。"""
        collector = StatsCollector()
        collector.start()

        # 在第0秒添加3个请求
        for _ in range(3):
            collector.add_result(RequestResult(
                success=True, status_code=200,
                response_time=0.01, response_size=100,
                timestamp=collector._start_time + 0.1,
                url='http://test', method='GET',
            ))

        # 在第1秒添加5个请求
        for _ in range(5):
            collector.add_result(RequestResult(
                success=True, status_code=200,
                response_time=0.01, response_size=100,
                timestamp=collector._start_time + 1.1,
                url='http://test', method='GET',
            ))

        # 在第2秒添加2个请求
        for _ in range(2):
            collector.add_result(RequestResult(
                success=True, status_code=200,
                response_time=0.01, response_size=100,
                timestamp=collector._start_time + 2.1,
                url='http://test', method='GET',
            ))

        collector.stop()
        stats = collector.compute()

        self.assertEqual(stats.time_series[0], 3)
        self.assertEqual(stats.time_series[1], 5)
        self.assertEqual(stats.time_series[2], 2)

    def test_error_classification(self):
        """测试错误分类。"""
        collector = StatsCollector()
        collector.start()

        error_types = [
            '请求超时 (5s)',
            'URL错误: Connection refused',
            'SSL Error: certificate verify failed',
            'DNS解析失败',
            'Connection refused',
            'HTTP 429: Too Many Requests',
            '请求异常: UnknownError: something',
        ]

        for i, error in enumerate(error_types):
            collector.add_result(RequestResult(
                success=False, status_code=0,
                response_time=0.01, response_size=0,
                error=error,
                timestamp=collector._start_time + i * 0.1,
                url='http://test', method='GET',
            ))

        collector.stop()
        stats = collector.compute()

        self.assertEqual(stats.failed_requests, 7)
        self.assertIn('Timeout', stats.errors)
        self.assertIn('Connection Refused', stats.errors)
        self.assertIn('SSL Error', stats.errors)
        self.assertIn('DNS Error', stats.errors)
        self.assertIn('Rate Limited', stats.errors)
        self.assertIn('Other Error', stats.errors)
        # 'URL错误: Connection refused' 和 'Connection refused' 都分类为 Connection Refused
        self.assertEqual(stats.errors['Connection Refused'], 2)

    def test_throughput_calculation(self):
        """测试吞吐量计算。"""
        collector = StatsCollector()
        collector.start()

        for i in range(100):
            collector.add_result(RequestResult(
                success=True, status_code=200,
                response_time=0.01, response_size=100,
                timestamp=collector._start_time + i * 0.01,
                url='http://test', method='GET',
            ))

        collector.stop()
        stats = collector.compute()

        # 100个请求在约1秒内完成
        self.assertGreater(stats.requests_per_second, 50)
        self.assertGreater(stats.bytes_per_second, 5000)

    def test_to_dict(self):
        """测试转换为字典。"""
        collector = StatsCollector()
        collector.start()

        collector.add_result(RequestResult(
            success=True, status_code=200,
            response_time=0.05, response_size=500,
            timestamp=collector._start_time + 0.1,
            url='http://test', method='GET',
        ))

        collector.stop()
        stats = collector.compute()
        d = stats.to_dict()

        self.assertIsInstance(d, dict)
        self.assertIn('total_requests', d)
        self.assertIn('response_time', d)
        self.assertIn('status_codes', d)
        self.assertIn('errors', d)
        self.assertIn('time_series', d)
        self.assertEqual(d['total_requests'], 1)
        self.assertIn('min', d['response_time'])
        self.assertIn('p95', d['response_time'])
        self.assertIn('p99', d['response_time'])


if __name__ == '__main__':
    unittest.main()
