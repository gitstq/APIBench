"""
命令行参数解析模块

使用argparse实现CLI命令和参数解析。
"""

import argparse
import sys
from typing import List, Optional


def create_parser() -> argparse.ArgumentParser:
    """
    创建命令行参数解析器。

    Returns:
        配置好的ArgumentParser实例
    """
    parser = argparse.ArgumentParser(
        prog='apibench',
        description='APIBench - 轻量级API性能基准测试工具',
        epilog='示例:\n'
               '  apibench run https://example.com -c 10 -n 100\n'
               '  apibench run --config benchmark.yaml\n'
               '  apibench report result.json --format html',
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    parser.add_argument(
        '-v', '--version',
        action='version',
        version=f'%(prog)s {__import__("apibench").__version__}',
    )

    subparsers = parser.add_subparsers(dest='command', help='可用命令')

    # run 命令
    run_parser = subparsers.add_parser('run', help='运行基准测试')

    # 位置参数：URL
    run_parser.add_argument(
        'url',
        nargs='?',
        default=None,
        help='目标URL（与--config二选一）',
    )

    # 配置文件
    run_parser.add_argument(
        '--config', '-c',
        type=str,
        default=None,
        help='YAML配置文件路径',
    )

    # 并发数
    run_parser.add_argument(
        '--concurrency', '-C',
        type=int,
        default=None,
        help='并发数（默认: 1）',
    )

    # 请求数
    run_parser.add_argument(
        '--requests', '-n',
        type=int,
        default=None,
        help='总请求数（与--duration二选一）',
    )

    # 持续时间
    run_parser.add_argument(
        '--duration', '-d',
        type=str,
        default=None,
        help='持续时间（如 30s, 5m, 1h）',
    )

    # HTTP方法
    run_parser.add_argument(
        '--method', '-m',
        type=str,
        default=None,
        choices=['GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS'],
        help='HTTP方法（默认: GET）',
    )

    # 请求头
    run_parser.add_argument(
        '--headers', '-H',
        type=str,
        action='append',
        default=None,
        help='自定义请求头（格式: "Key: Value"，可多次使用）',
    )

    # 请求体
    run_parser.add_argument(
        '--body', '-b',
        type=str,
        default=None,
        help='请求体（POST/PUT/PATCH）',
    )

    # 超时时间
    run_parser.add_argument(
        '--timeout', '-t',
        type=int,
        default=None,
        help='请求超时时间（秒，默认: 30）',
    )

    # 预热请求数
    run_parser.add_argument(
        '--warmup', '-w',
        type=int,
        default=None,
        help='预热请求数（默认: 0）',
    )

    # 逐步加压
    run_parser.add_argument(
        '--ramp-up',
        type=int,
        default=None,
        help='逐步加压时间（秒，默认: 0）',
    )

    # 输出格式
    run_parser.add_argument(
        '--format', '-f',
        type=str,
        default=None,
        choices=['json', 'html', 'markdown', 'md'],
        help='输出报告格式（可多次使用）',
    )

    # 输出目录
    run_parser.add_argument(
        '--output', '-o',
        type=str,
        default=None,
        help='输出文件路径或目录',
    )

    # 不验证SSL
    run_parser.add_argument(
        '--no-ssl-verify',
        action='store_true',
        default=False,
        help='禁用SSL证书验证',
    )

    # report 命令
    report_parser = subparsers.add_parser('report', help='从结果文件生成报告')

    report_parser.add_argument(
        'input_file',
        type=str,
        help='输入的JSON结果文件',
    )

    report_parser.add_argument(
        '--format', '-f',
        type=str,
        default='terminal',
        choices=['json', 'html', 'markdown', 'md', 'terminal'],
        help='输出格式（默认: terminal）',
    )

    report_parser.add_argument(
        '--output', '-o',
        type=str,
        default=None,
        help='输出文件路径',
    )

    return parser


def parse_headers(header_list: Optional[List[str]]) -> dict:
    """
    解析命令行传入的headers参数。

    Args:
        header_list: headers列表，格式为 ["Key: Value", ...]

    Returns:
        headers字典
    """
    headers = {}
    if not header_list:
        return headers

    for h in header_list:
        if ':' not in h:
            print(f"警告: 忽略格式错误的header: {h}", file=sys.stderr)
            continue

        key, value = h.split(':', 1)
        headers[key.strip()] = value.strip()

    return headers


def parse_args(args: Optional[List[str]] = None) -> argparse.Namespace:
    """
    解析命令行参数。

    Args:
        args: 参数列表（None则使用sys.argv）

    Returns:
        解析后的命名空间
    """
    parser = create_parser()
    return parser.parse_args(args)
