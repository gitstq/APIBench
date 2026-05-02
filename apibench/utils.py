"""
工具函数模块

提供项目中通用的辅助函数。
"""

import re
import time
from typing import Optional


def parse_duration(duration_str: str) -> float:
    """
    解析持续时间字符串为秒数。

    支持格式：'30s', '5m', '1h', '1m30s', '90'（默认秒）

    Args:
        duration_str: 持续时间字符串

    Returns:
        秒数（浮点数）

    Raises:
        ValueError: 当格式无法解析时
    """
    if not duration_str:
        raise ValueError("持续时间字符串不能为空")

    duration_str = duration_str.strip().lower()

    # 纯数字，默认为秒
    if duration_str.isdigit():
        return float(duration_str)

    total_seconds = 0.0
    # 匹配 数字+单位 的模式
    pattern = r'(\d+(?:\.\d+)?)\s*(h|m|s)'
    matches = re.findall(pattern, duration_str)

    if not matches:
        raise ValueError(f"无法解析持续时间: {duration_str}")

    for value, unit in matches:
        value = float(value)
        if unit == 'h':
            total_seconds += value * 3600
        elif unit == 'm':
            total_seconds += value * 60
        elif unit == 's':
            total_seconds += value

    return total_seconds


def format_duration(seconds: float) -> str:
    """
    将秒数格式化为人类可读的持续时间字符串。

    Args:
        seconds: 秒数

    Returns:
        格式化字符串，如 '1h 30m 5s'
    """
    if seconds < 0:
        return "0s"

    hours = int(seconds // 3600)
    minutes = int((seconds % 3600) // 60)
    secs = seconds % 60

    parts = []
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    if secs > 0 or not parts:
        parts.append(f"{secs:.1f}s" if secs != int(secs) else f"{int(secs)}s")

    return " ".join(parts)


def format_bytes(size: int) -> str:
    """
    将字节数格式化为人类可读的字符串。

    Args:
        size: 字节数

    Returns:
        格式化字符串，如 '1.5 KB', '2.3 MB'
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if abs(size) < 1024.0:
            return f"{size:.1f} {unit}" if size != int(size) else f"{int(size)} {unit}"
        size /= 1024.0
    return f"{size:.1f} PB"


def validate_url(url: str) -> bool:
    """
    验证URL格式是否合法。

    Args:
        url: 待验证的URL

    Returns:
        URL是否合法
    """
    pattern = re.compile(
        r'^https?://'  # http:// 或 https://
        r'(?:(?:[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?\.)+'  # 域名
        r'(?:[A-Z]{2,6}\.?|[A-Z0-9-]{2,}\.?)|'  # 顶级域名
        r'localhost|'  # localhost
        r'\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3})'  # IP地址
        r'(?::\d+)?'  # 端口
        r'(?:/?|[/?]\S+)$', re.IGNORECASE
    )
    return bool(pattern.match(url))


def get_timestamp() -> float:
    """
    获取当前高精度时间戳。

    Returns:
        当前时间（秒，浮点数）
    """
    return time.perf_counter()


class Timer:
    """
    简单的计时器上下文管理器。

    用法:
        with Timer() as t:
            do_something()
        elapsed = t.elapsed
    """

    def __init__(self):
        self.elapsed: float = 0.0
        self._start: float = 0.0

    def __enter__(self) -> "Timer":
        self._start = time.perf_counter()
        return self

    def __exit__(self, *args):
        self.elapsed = time.perf_counter() - self._start


def truncate_string(s: str, max_length: int = 100, suffix: str = "...") -> str:
    """
    截断字符串到指定长度。

    Args:
        s: 原始字符串
        max_length: 最大长度
        suffix: 截断后缀

    Returns:
        截断后的字符串
    """
    if len(s) <= max_length:
        return s
    return s[: max_length - len(suffix)] + suffix


def safe_file_write(filepath: str, content: str) -> None:
    """
    安全地写入文件（原子写入）。

    先写入临时文件，然后重命名，避免写入中断导致文件损坏。

    Args:
        filepath: 目标文件路径
        content: 文件内容
    """
    import os
    import tempfile

    dirpath = os.path.dirname(filepath)
    if dirpath and not os.path.exists(dirpath):
        os.makedirs(dirpath, exist_ok=True)

    fd, tmp_path = tempfile.mkstemp(dir=dirpath, suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(content)
        os.replace(tmp_path, filepath)
    except Exception:
        # 清理临时文件
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)
        raise
