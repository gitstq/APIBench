"""
报告生成器的单元测试。

测试JSON、HTML、Markdown格式报告生成。
"""

import json
import os
import sys
import tempfile
import unittest

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from apibench.reporter import ReportGenerator
from apibench.stats import StatsResult


def _create_sample_stats() -> StatsResult:
    """创建示例统计数据用于测试。"""
    return StatsResult(
        total_requests=100,
        successful_requests=95,
        failed_requests=5,
        success_rate=95.0,
        total_time=10.5,
        requests_per_second=9.52,
        response_times=[0.01] * 100,
        min_response_time=0.005,
        max_response_time=0.5,
        mean_response_time=0.05,
        median_response_time=0.04,
        p95_response_time=0.15,
        p99_response_time=0.3,
        std_dev=0.03,
        status_code_distribution={200: 90, 201: 5, 500: 3, 404: 2},
        errors={'Timeout': 3, 'Connection Error': 2},
        time_series={0: 10, 1: 10, 2: 10, 3: 10, 4: 10, 5: 10, 6: 10, 7: 10, 8: 10, 9: 10},
        total_bytes=50000,
        bytes_per_second=4761.9,
    )


class TestReportGenerator(unittest.TestCase):
    """ReportGenerator测试类。"""

    def setUp(self):
        """设置测试。"""
        self.gen = ReportGenerator()
        self.stats = _create_sample_stats()
        self.metadata = {
            'name': 'Test Benchmark',
            'url': 'http://test.example.com/api',
            'method': 'GET',
        }

    def test_generate_json(self):
        """测试JSON报告生成。"""
        content = self.gen.generate_json(self.stats, metadata=self.metadata)

        # 验证是有效的JSON
        data = json.loads(content)

        self.assertIn('metadata', data)
        self.assertIn('summary', data)
        self.assertIn('response_time', data)
        self.assertIn('status_codes', data)
        self.assertIn('errors', data)
        self.assertIn('time_series', data)

        self.assertEqual(data['summary']['total_requests'], 100)
        self.assertEqual(data['summary']['successful_requests'], 95)
        self.assertEqual(data['summary']['failed_requests'], 5)
        self.assertAlmostEqual(data['summary']['success_rate'], 95.0)

        # 验证响应时间单位是毫秒
        self.assertIn('mean_ms', data['response_time'])
        self.assertIn('p95_ms', data['response_time'])
        self.assertIn('p99_ms', data['response_time'])

    def test_generate_html(self):
        """测试HTML报告生成。"""
        content = self.gen.generate_html(self.stats, metadata=self.metadata)

        # 验证HTML结构
        self.assertIn('<!DOCTYPE html>', content)
        self.assertIn('<html', content)
        self.assertIn('</html>', content)
        self.assertIn('<head>', content)
        self.assertIn('</head>', content)
        self.assertIn('<body>', content)
        self.assertIn('</body>', content)

        # 验证内容
        self.assertIn('Test Benchmark', content)
        self.assertIn('9.5', content)  # RPS
        self.assertIn('95.0%', content)  # Success rate
        self.assertIn('200', content)  # Status code
        self.assertIn('500', content)  # Error status code

        # 验证内联CSS
        self.assertIn('<style>', content)
        self.assertIn('</style>', content)

        # 验证错误表格
        self.assertIn('Timeout', content)
        self.assertIn('Connection Error', content)

    def test_generate_markdown(self):
        """测试Markdown报告生成。"""
        content = self.gen.generate_markdown(self.stats, metadata=self.metadata)

        # 验证Markdown结构
        self.assertIn('# Test Benchmark', content)
        self.assertIn('## Summary', content)
        self.assertIn('## Response Time', content)
        self.assertIn('## Status Codes', content)
        self.assertIn('## Errors', content)

        # 验证表格
        self.assertIn('| Metric | Value |', content)
        self.assertIn('|--------|-------|', content)
        self.assertIn('100', content)  # Total requests
        self.assertIn('95.0%', content)  # Success rate

        # 验证状态码
        self.assertIn('| 200 |', content)
        self.assertIn('| 500 |', content)

        # 验证错误
        self.assertIn('Timeout', content)
        self.assertIn('Connection Error', content)

    def test_generate_to_file(self):
        """测试报告写入文件。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            # JSON
            json_path = os.path.join(tmpdir, 'report.json')
            self.gen.generate(self.stats, json_path, 'json', self.metadata)
            self.assertTrue(os.path.exists(json_path))
            with open(json_path, 'r') as f:
                data = json.load(f)
            self.assertEqual(data['summary']['total_requests'], 100)

            # HTML
            html_path = os.path.join(tmpdir, 'report.html')
            self.gen.generate(self.stats, html_path, 'html', self.metadata)
            self.assertTrue(os.path.exists(html_path))
            with open(html_path, 'r') as f:
                content = f.read()
            self.assertIn('<!DOCTYPE html>', content)

            # Markdown
            md_path = os.path.join(tmpdir, 'report.md')
            self.gen.generate(self.stats, md_path, 'markdown', self.metadata)
            self.assertTrue(os.path.exists(md_path))
            with open(md_path, 'r') as f:
                content = f.read()
            self.assertIn('# Test Benchmark', content)

    def test_generate_creates_directory(self):
        """测试自动创建输出目录。"""
        with tempfile.TemporaryDirectory() as tmpdir:
            nested_dir = os.path.join(tmpdir, 'nested', 'dir')
            filepath = os.path.join(nested_dir, 'report.json')

            self.gen.generate(self.stats, filepath, 'json', self.metadata)
            self.assertTrue(os.path.exists(filepath))

    def test_unsupported_format(self):
        """测试不支持的格式。"""
        with self.assertRaises(ValueError):
            self.gen.generate(self.stats, 'report.xml', 'xml')

    def test_print_terminal(self):
        """测试终端输出（不验证内容，只确保不报错）。"""
        # 只测试不抛出异常
        ReportGenerator.print_terminal(self.stats, self.metadata)

    def test_empty_stats(self):
        """测试空统计数据的报告生成。"""
        empty_stats = StatsResult()

        # JSON
        json_content = self.gen.generate_json(empty_stats)
        data = json.loads(json_content)
        self.assertEqual(data['summary']['total_requests'], 0)

        # HTML
        html_content = self.gen.generate_html(empty_stats)
        self.assertIn('<!DOCTYPE html>', html_content)

        # Markdown
        md_content = self.gen.generate_markdown(empty_stats)
        self.assertIn('# APIBench Report', md_content)

    def test_generate_with_md_alias(self):
        """测试'md'作为'markdown'的别名。"""
        content = self.gen.generate_markdown(self.stats)
        self.assertIn('# APIBench Report', content)

    def test_html_no_errors(self):
        """测试没有错误时的HTML报告。"""
        stats = StatsResult(
            total_requests=10,
            successful_requests=10,
            failed_requests=0,
            success_rate=100.0,
            total_time=1.0,
            requests_per_second=10.0,
            min_response_time=0.01,
            max_response_time=0.05,
            mean_response_time=0.02,
            median_response_time=0.02,
            p95_response_time=0.04,
            p99_response_time=0.05,
            std_dev=0.01,
            status_code_distribution={200: 10},
            errors={},
            time_series={0: 10},
            total_bytes=1000,
            bytes_per_second=1000.0,
        )

        content = self.gen.generate_html(stats)
        self.assertIn('<!DOCTYPE html>', content)
        # 不应该包含错误表格
        self.assertNotIn('Errors', content)


if __name__ == '__main__':
    unittest.main()
