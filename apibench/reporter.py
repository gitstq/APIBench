"""
报告生成器模块

支持多种格式的报告输出：JSON、HTML、Markdown和终端表格。
"""

import json
import os
import time
from datetime import datetime
from typing import Any, Dict, List, Optional

from .stats import StatsResult
from .utils import format_bytes, format_duration


class ReportGenerator:
    """
    报告生成器。

    支持JSON、HTML、Markdown和终端格式。

    用法:
        gen = ReportGenerator()
        gen.generate_json(stats, 'output.json')
        gen.generate_html(stats, 'output.html')
        gen.generate_markdown(stats, 'output.md')
    """

    def generate(
        self,
        stats: StatsResult,
        output_path: str,
        format_type: str = 'json',
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        生成报告。

        Args:
            stats: 统计结果
            output_path: 输出文件路径
            format_type: 报告格式 (json/html/markdown)
            metadata: 额外的元数据

        Returns:
            生成的报告内容
        """
        generators = {
            'json': self.generate_json,
            'html': self.generate_html,
            'markdown': self.generate_markdown,
            'md': self.generate_markdown,
        }

        generator = generators.get(format_type.lower())
        if generator is None:
            raise ValueError(f"不支持的报告格式: {format_type}，支持: {', '.join(generators.keys())}")

        content = generator(stats, output_path, metadata)

        # 确保输出目录存在
        dirpath = os.path.dirname(output_path)
        if dirpath and not os.path.exists(dirpath):
            os.makedirs(dirpath, exist_ok=True)

        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(content)

        return content

    def generate_json(
        self,
        stats: StatsResult,
        output_path: str = '',
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        生成JSON格式报告。

        Args:
            stats: 统计结果
            output_path: 输出文件路径（未使用，保持接口一致）
            metadata: 额外的元数据

        Returns:
            JSON字符串
        """
        report = {
            'metadata': {
                'generator': 'APIBench',
                'version': '1.0.0',
                'timestamp': datetime.now().isoformat(),
                **(metadata or {}),
            },
            'summary': {
                'total_requests': stats.total_requests,
                'successful_requests': stats.successful_requests,
                'failed_requests': stats.failed_requests,
                'success_rate': round(stats.success_rate, 2),
                'total_time': round(stats.total_time, 3),
                'requests_per_second': round(stats.requests_per_second, 2),
                'total_bytes': stats.total_bytes,
                'bytes_per_second': round(stats.bytes_per_second, 2),
            },
            'response_time': {
                'min_ms': round(stats.min_response_time * 1000, 2),
                'max_ms': round(stats.max_response_time * 1000, 2),
                'mean_ms': round(stats.mean_response_time * 1000, 2),
                'median_ms': round(stats.median_response_time * 1000, 2),
                'p95_ms': round(stats.p95_response_time * 1000, 2),
                'p99_ms': round(stats.p99_response_time * 1000, 2),
                'std_dev_ms': round(stats.std_dev * 1000, 2),
            },
            'status_codes': {str(k): v for k, v in stats.status_code_distribution.items()},
            'errors': stats.errors,
            'time_series': {str(k): v for k, v in sorted(stats.time_series.items())},
        }

        return json.dumps(report, indent=2, ensure_ascii=False)

    def generate_html(
        self,
        stats: StatsResult,
        output_path: str = '',
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        生成HTML格式报告（内联CSS，单文件）。

        Args:
            stats: 统计结果
            output_path: 输出文件路径（未使用，保持接口一致）
            metadata: 额外的元数据

        Returns:
            HTML字符串
        """
        meta = metadata or {}
        name = meta.get('name', 'APIBench Report')
        url = meta.get('url', '')
        method = meta.get('method', 'GET')

        # 构建状态码表格行
        status_rows = ''
        for code, count in sorted(stats.status_code_distribution.items()):
            color = '#2ecc71' if 200 <= code < 300 else '#e74c3c' if code >= 400 else '#f39c12'
            status_rows += f'''
            <tr>
                <td><span style="color:{color};font-weight:bold;">{code}</span></td>
                <td>{count}</td>
                <td>{count / stats.total_requests * 100:.1f}%</td>
            </tr>'''

        # 构建错误表格行
        error_rows = ''
        for error_type, count in sorted(stats.errors.items(), key=lambda x: -x[1]):
            error_rows += f'''
            <tr>
                <td>{error_type}</td>
                <td>{count}</td>
            </tr>'''

        # 构建时间序列数据（用于简单的文本柱状图）
        time_series_bars = ''
        max_rps = max(stats.time_series.values()) if stats.time_series else 1
        for second, count in sorted(stats.time_series.items()):
            bar_width = int(count / max_rps * 100) if max_rps > 0 else 0
            time_series_bars += f'''
            <div class="bar-row">
                <span class="bar-label">{second}s</span>
                <div class="bar-container">
                    <div class="bar" style="width:{bar_width}%;"></div>
                </div>
                <span class="bar-value">{count}</span>
            </div>'''

        html = f'''<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{name} - APIBench Report</title>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #f5f7fa;
            color: #333;
            line-height: 1.6;
            padding: 20px;
        }}
        .container {{ max-width: 1000px; margin: 0 auto; }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 12px;
            margin-bottom: 24px;
        }}
        .header h1 {{ font-size: 24px; margin-bottom: 8px; }}
        .header .meta {{ opacity: 0.85; font-size: 14px; }}
        .card {{
            background: white;
            border-radius: 12px;
            padding: 24px;
            margin-bottom: 20px;
            box-shadow: 0 2px 8px rgba(0,0,0,0.08);
        }}
        .card h2 {{
            font-size: 18px;
            margin-bottom: 16px;
            padding-bottom: 12px;
            border-bottom: 2px solid #f0f0f0;
            color: #444;
        }}
        .metrics {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
            gap: 16px;
        }}
        .metric {{
            text-align: center;
            padding: 16px;
            background: #f8f9fa;
            border-radius: 8px;
        }}
        .metric .value {{
            font-size: 28px;
            font-weight: 700;
            color: #667eea;
        }}
        .metric .label {{
            font-size: 13px;
            color: #888;
            margin-top: 4px;
        }}
        .metric.success .value {{ color: #2ecc71; }}
        .metric.error .value {{ color: #e74c3c; }}
        table {{
            width: 100%;
            border-collapse: collapse;
        }}
        th, td {{
            padding: 10px 16px;
            text-align: left;
            border-bottom: 1px solid #f0f0f0;
        }}
        th {{
            font-weight: 600;
            color: #666;
            font-size: 13px;
            text-transform: uppercase;
        }}
        tr:hover {{ background: #f8f9fa; }}
        .bar-row {{
            display: flex;
            align-items: center;
            margin-bottom: 4px;
        }}
        .bar-label {{
            width: 40px;
            font-size: 12px;
            color: #888;
        }}
        .bar-container {{
            flex: 1;
            background: #f0f0f0;
            border-radius: 4px;
            height: 20px;
            margin: 0 8px;
            overflow: hidden;
        }}
        .bar {{
            height: 100%;
            background: linear-gradient(90deg, #667eea, #764ba2);
            border-radius: 4px;
            transition: width 0.3s;
        }}
        .bar-value {{
            width: 40px;
            font-size: 12px;
            color: #666;
            text-align: right;
        }}
        .footer {{
            text-align: center;
            color: #aaa;
            font-size: 12px;
            margin-top: 20px;
        }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>{name}</h1>
            <div class="meta">
                {method} {url} | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} | {format_duration(stats.total_time)}
            </div>
        </div>

        <div class="card">
            <h2>Overview</h2>
            <div class="metrics">
                <div class="metric">
                    <div class="value">{stats.requests_per_second:.1f}</div>
                    <div class="label">Requests/sec</div>
                </div>
                <div class="metric success">
                    <div class="value">{stats.success_rate:.1f}%</div>
                    <div class="label">Success Rate</div>
                </div>
                <div class="metric">
                    <div class="value">{stats.total_requests}</div>
                    <div class="label">Total Requests</div>
                </div>
                <div class="metric">
                    <div class="value">{format_duration(stats.total_time)}</div>
                    <div class="label">Total Time</div>
                </div>
                <div class="metric">
                    <div class="value">{format_bytes(stats.total_bytes)}</div>
                    <div class="label">Total Data</div>
                </div>
                <div class="metric error">
                    <div class="value">{stats.failed_requests}</div>
                    <div class="label">Failed Requests</div>
                </div>
            </div>
        </div>

        <div class="card">
            <h2>Response Time (ms)</h2>
            <div class="metrics">
                <div class="metric">
                    <div class="value">{stats.mean_response_time * 1000:.1f}</div>
                    <div class="label">Mean</div>
                </div>
                <div class="metric">
                    <div class="value">{stats.median_response_time * 1000:.1f}</div>
                    <div class="label">Median</div>
                </div>
                <div class="metric">
                    <div class="value">{stats.p95_response_time * 1000:.1f}</div>
                    <div class="label">P95</div>
                </div>
                <div class="metric">
                    <div class="value">{stats.p99_response_time * 1000:.1f}</div>
                    <div class="label">P99</div>
                </div>
                <div class="metric">
                    <div class="value">{stats.min_response_time * 1000:.1f}</div>
                    <div class="label">Min</div>
                </div>
                <div class="metric">
                    <div class="value">{stats.max_response_time * 1000:.1f}</div>
                    <div class="label">Max</div>
                </div>
            </div>
        </div>

        <div class="card">
            <h2>Status Codes</h2>
            <table>
                <thead>
                    <tr><th>Status Code</th><th>Count</th><th>Percentage</th></tr>
                </thead>
                <tbody>{status_rows}</tbody>
            </table>
        </div>

        <div class="card">
            <h2>Requests per Second</h2>
            {time_series_bars if time_series_bars else '<p style="color:#aaa;">No time series data</p>'}
        </div>

        {'<div class="card"><h2>Errors</h2><table><thead><tr><th>Error Type</th><th>Count</th></tr></thead><tbody>' + error_rows + '</tbody></table></div>' if error_rows else ''}

        <div class="footer">
            Generated by APIBench v1.0.0 | {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
        </div>
    </div>
</body>
</html>'''

        return html

    def generate_markdown(
        self,
        stats: StatsResult,
        output_path: str = '',
        metadata: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        生成Markdown格式报告。

        Args:
            stats: 统计结果
            output_path: 输出文件路径（未使用，保持接口一致）
            metadata: 额外的元数据

        Returns:
            Markdown字符串
        """
        meta = metadata or {}
        name = meta.get('name', 'APIBench Report')
        url = meta.get('url', '')
        method = meta.get('method', 'GET')

        lines = [
            f'# {name}',
            '',
            f'**Target:** `{method} {url}`',
            f'**Time:** {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}',
            f'**Duration:** {format_duration(stats.total_time)}',
            '',
            '---',
            '',
            '## Summary',
            '',
            '| Metric | Value |',
            '|--------|-------|',
            f'| Total Requests | {stats.total_requests} |',
            f'| Successful | {stats.successful_requests} |',
            f'| Failed | {stats.failed_requests} |',
            f'| Success Rate | {stats.success_rate:.1f}% |',
            f'| Requests/sec | {stats.requests_per_second:.2f} |',
            f'| Total Data | {format_bytes(stats.total_bytes)} |',
            f'| Data/sec | {format_bytes(int(stats.bytes_per_second))}/s |',
            '',
            '## Response Time',
            '',
            '| Metric | Value (ms) |',
            '|--------|-----------|',
            f'| Min | {stats.min_response_time * 1000:.2f} |',
            f'| Max | {stats.max_response_time * 1000:.2f} |',
            f'| Mean | {stats.mean_response_time * 1000:.2f} |',
            f'| Median | {stats.median_response_time * 1000:.2f} |',
            f'| P95 | {stats.p95_response_time * 1000:.2f} |',
            f'| P99 | {stats.p99_response_time * 1000:.2f} |',
            f'| Std Dev | {stats.std_dev * 1000:.2f} |',
            '',
        ]

        # 状态码分布
        if stats.status_code_distribution:
            lines.extend([
                '## Status Codes',
                '',
                '| Code | Count | Percentage |',
                '|------|-------|------------|',
            ])
            for code, count in sorted(stats.status_code_distribution.items()):
                pct = count / stats.total_requests * 100
                lines.append(f'| {code} | {count} | {pct:.1f}% |')
            lines.append('')

        # 错误统计
        if stats.errors:
            lines.extend([
                '## Errors',
                '',
                '| Type | Count |',
                '|------|-------|',
            ])
            for error_type, count in sorted(stats.errors.items(), key=lambda x: -x[1]):
                lines.append(f'| {error_type} | {count} |')
            lines.append('')

        # 时间序列
        if stats.time_series:
            lines.extend([
                '## Requests per Second',
                '',
                '| Second | Requests |',
                '|--------|----------|',
            ])
            for second, count in sorted(stats.time_series.items()):
                lines.append(f'| {second}s | {count} |')
            lines.append('')

        lines.extend([
            '---',
            '',
            f'*Generated by APIBench v1.0.0*',
        ])

        return '\n'.join(lines)

    @staticmethod
    def print_terminal(stats: StatsResult, metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        在终端打印格式化的结果摘要。

        Args:
            stats: 统计结果
            metadata: 额外的元数据
        """
        meta = metadata or {}

        # 颜色代码
        GREEN = '\033[92m'
        RED = '\033[91m'
        YELLOW = '\033[93m'
        CYAN = '\033[96m'
        BOLD = '\033[1m'
        RESET = '\033[0m'

        print()
        print(f"{BOLD}{'=' * 60}{RESET}")
        print(f"{BOLD}{CYAN}  APIBench - Performance Report{RESET}")
        print(f"{BOLD}{'=' * 60}{RESET}")
        print()

        # 基本信息
        if meta.get('url'):
            print(f"  {BOLD}Target:{RESET}   {meta.get('method', 'GET')} {meta['url']}")
        if meta.get('name'):
            print(f"  {BOLD}Name:{RESET}     {meta['name']}")
        print(f"  {BOLD}Time:{RESET}     {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()

        # Summary
        print(f"  {BOLD}--- Summary ---{RESET}")
        print(f"  Total Requests:    {stats.total_requests}")
        success_color = GREEN if stats.success_rate >= 99 else YELLOW if stats.success_rate >= 95 else RED
        print(f"  Success Rate:      {success_color}{stats.success_rate:.1f}%{RESET}")
        print(f"  Failed:            {RED}{stats.failed_requests}{RESET}")
        print(f"  Requests/sec:      {CYAN}{stats.requests_per_second:.2f}{RESET}")
        print(f"  Total Time:        {format_duration(stats.total_time)}")
        print(f"  Total Data:        {format_bytes(stats.total_bytes)}")
        print()

        # Response Time
        print(f"  {BOLD}--- Response Time (ms) ---{RESET}")
        print(f"  Min:       {stats.min_response_time * 1000:.2f}")
        print(f"  Mean:      {stats.mean_response_time * 1000:.2f}")
        print(f"  Median:    {stats.median_response_time * 1000:.2f}")
        print(f"  P95:       {YELLOW}{stats.p95_response_time * 1000:.2f}{RESET}")
        print(f"  P99:       {RED}{stats.p99_response_time * 1000:.2f}{RESET}")
        print(f"  Max:       {stats.max_response_time * 1000:.2f}")
        print(f"  Std Dev:   {stats.std_dev * 1000:.2f}")
        print()

        # Status Codes
        if stats.status_code_distribution:
            print(f"  {BOLD}--- Status Codes ---{RESET}")
            for code, count in sorted(stats.status_code_distribution.items()):
                color = GREEN if 200 <= code < 300 else RED if code >= 400 else YELLOW
                pct = count / stats.total_requests * 100
                print(f"  {color}{code}{RESET}: {count} ({pct:.1f}%)")
            print()

        # Errors
        if stats.errors:
            print(f"  {BOLD}--- Errors ---{RESET}")
            for error_type, count in sorted(stats.errors.items(), key=lambda x: -x[1]):
                print(f"  {RED}{error_type}{RESET}: {count}")
            print()

        print(f"{BOLD}{'=' * 60}{RESET}")
        print()
