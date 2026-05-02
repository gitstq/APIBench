"""
CLI入口模块

APIBench命令行工具的入口点。
"""

import json
import os
import sys
import time
from datetime import datetime
from typing import Optional

from . import __version__
from .cli import parse_args, parse_headers
from .config import Config
from .reporter import ReportGenerator
from .runner import BenchmarkRunner
from .stats import StatsResult
from .utils import parse_duration


def _generate_output_filename(
    format_type: str,
    output_path: Optional[str],
    url: Optional[str] = None,
) -> str:
    """
    生成输出文件路径。

    Args:
        format_type: 文件格式
        output_path: 用户指定的输出路径
        url: 目标URL（用于生成默认文件名）

    Returns:
        完整的输出文件路径
    """
    if output_path:
        # 如果是目录，在目录下生成文件
        if os.path.isdir(output_path):
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            ext = {'json': '.json', 'html': '.html', 'markdown': '.md', 'md': '.md'}
            filename = f"apibench_{timestamp}{ext.get(format_type, '.txt')}"
            return os.path.join(output_path, filename)
        return output_path

    # 默认输出到当前目录
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    ext = {'json': '.json', 'html': '.html', 'markdown': '.md', 'md': '.md'}
    return f"apibench_{timestamp}{ext.get(format_type, '.txt')}"


def _save_results_json(stats: StatsResult, filepath: str, metadata: dict) -> None:
    """
    保存原始结果为JSON文件。

    Args:
        stats: 统计结果
        filepath: 输出路径
        metadata: 元数据
    """
    gen = ReportGenerator()
    content = gen.generate_json(stats, filepath, metadata)

    dirpath = os.path.dirname(filepath)
    if dirpath and not os.path.exists(dirpath):
        os.makedirs(dirpath, exist_ok=True)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(content)


def cmd_run(args) -> int:
    """
    执行基准测试命令。

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    # 从配置文件运行
    if args.config:
        try:
            config = Config.from_yaml(args.config)
        except FileNotFoundError as e:
            print(f"错误: {e}", file=sys.stderr)
            return 1
        except ValueError as e:
            print(f"配置错误: {e}", file=sys.stderr)
            return 1

        # 验证配置
        errors = config.validate()
        if errors:
            print("配置验证失败:", file=sys.stderr)
            for err in errors:
                print(f"  - {err}", file=sys.stderr)
            return 1

        # CLI参数覆盖配置
        if args.concurrency is not None:
            config.settings['concurrency'] = args.concurrency
        if args.requests is not None:
            config.settings['requests'] = args.requests
        if args.duration is not None:
            config.settings['duration'] = parse_duration(args.duration)
        if args.timeout is not None:
            config.settings['timeout'] = args.timeout
        if args.warmup is not None:
            config.settings['warmup'] = args.warmup
        if args.ramp_up is not None:
            config.settings['ramp_up'] = args.ramp_up

        runner = BenchmarkRunner()
        results = runner.run_from_config(config)

        # 生成报告
        output_dir = args.output or config.output.get('dir', './results')
        formats = args.format
        if not formats:
            formats = config.output.get('format', ['json'])
        if isinstance(formats, str):
            formats = [formats]

        gen = ReportGenerator()
        for ep_name, stats in results.items():
            metadata = {
                'name': f"{config.name} - {ep_name}",
                'url': '',
            }

            # 终端输出
            ReportGenerator.print_terminal(stats, metadata)

            # 文件输出
            for fmt in formats:
                safe_name = ep_name.replace(' ', '_').replace('/', '_')
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                ext = {'json': '.json', 'html': '.html', 'markdown': '.md', 'md': '.md'}
                filepath = os.path.join(output_dir, f"{safe_name}_{timestamp}{ext.get(fmt, '.txt')}")
                gen.generate(stats, filepath, fmt, metadata)
                print(f"  报告已保存: {filepath}")

        return 0

    # 从命令行参数运行
    if not args.url:
        print("错误: 请指定URL或使用--config指定配置文件", file=sys.stderr)
        print("使用 'apibench run --help' 查看帮助", file=sys.stderr)
        return 1

    # 解析参数
    url = args.url
    method = args.method or 'GET'
    concurrency = args.concurrency or 1
    requests = args.requests
    duration = None
    if args.duration:
        try:
            duration = parse_duration(args.duration)
        except ValueError as e:
            print(f"错误: {e}", file=sys.stderr)
            return 1

    headers = parse_headers(args.headers)
    body = args.body
    timeout = args.timeout or 30
    warmup = args.warmup or 0
    ramp_up = args.ramp_up or 0
    ssl_verify = not args.no_ssl_verify

    # 参数验证
    if requests is None and duration is None:
        requests = 100  # 默认100个请求

    # 运行测试
    runner = BenchmarkRunner()
    try:
        stats = runner.run(
            url=url,
            method=method,
            concurrency=concurrency,
            requests=requests,
            duration=duration,
            headers=headers,
            body=body,
            timeout=timeout,
            warmup=warmup,
            ramp_up=ramp_up,
            ssl_verify=ssl_verify,
        )
    except ValueError as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n测试被用户中断")
        runner.stop()
        return 130

    # 元数据
    metadata = {
        'name': 'APIBench Test',
        'url': url,
        'method': method,
        'concurrency': concurrency,
    }

    # 终端输出
    ReportGenerator.print_terminal(stats, metadata)

    # 文件输出
    if args.format:
        formats = [args.format] if isinstance(args.format, str) else args.format
        gen = ReportGenerator()
        for fmt in formats:
            filepath = _generate_output_filename(fmt, args.output, url)
            gen.generate(stats, filepath, fmt, metadata)
            print(f"  报告已保存: {filepath}")
    else:
        # 默认保存JSON结果
        filepath = _generate_output_filename('json', args.output, url)
        _save_results_json(stats, filepath, metadata)
        print(f"  结果已保存: {filepath}")

    return 0


def cmd_report(args) -> int:
    """
    从结果文件生成报告命令。

    Args:
        args: 命令行参数

    Returns:
        退出码
    """
    if not os.path.exists(args.input_file):
        print(f"错误: 文件不存在: {args.input_file}", file=sys.stderr)
        return 1

    try:
        with open(args.input_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
    except json.JSONDecodeError as e:
        print(f"JSON解析错误: {e}", file=sys.stderr)
        return 1

    # 从JSON数据重建StatsResult
    summary = data.get('summary', {})
    rt = data.get('response_time', {})

    stats = StatsResult(
        total_requests=summary.get('total_requests', 0),
        successful_requests=summary.get('successful_requests', 0),
        failed_requests=summary.get('failed_requests', 0),
        success_rate=summary.get('success_rate', 0),
        total_time=summary.get('total_time', 0),
        requests_per_second=summary.get('requests_per_second', 0),
        min_response_time=rt.get('min_ms', 0) / 1000,
        max_response_time=rt.get('max_ms', 0) / 1000,
        mean_response_time=rt.get('mean_ms', 0) / 1000,
        median_response_time=rt.get('median_ms', 0) / 1000,
        p95_response_time=rt.get('p95_ms', 0) / 1000,
        p99_response_time=rt.get('p99_ms', 0) / 1000,
        std_dev=rt.get('std_dev_ms', 0) / 1000,
        total_bytes=summary.get('total_bytes', 0),
        bytes_per_second=summary.get('bytes_per_second', 0),
        status_code_distribution={int(k): v for k, v in data.get('status_codes', {}).items()},
        errors=data.get('errors', {}),
        time_series={int(k): v for k, v in data.get('time_series', {}).items()},
    )

    metadata = data.get('metadata', {})

    format_type = args.format
    if format_type == 'terminal':
        ReportGenerator.print_terminal(stats, metadata)
        return 0

    gen = ReportGenerator()
    filepath = _generate_output_filename(format_type, args.output)
    gen.generate(stats, filepath, format_type, metadata)
    print(f"报告已保存: {filepath}")

    return 0


def main(args: Optional[list] = None) -> int:
    """
    主入口函数。

    Args:
        args: 命令行参数（None则使用sys.argv）

    Returns:
        退出码
    """
    parsed = parse_args(args)

    if not parsed.command:
        parse_args(['--help'])
        return 0

    if parsed.command == 'run':
        return cmd_run(parsed)
    elif parsed.command == 'report':
        return cmd_report(parsed)
    else:
        print(f"未知命令: {parsed.command}", file=sys.stderr)
        return 1
