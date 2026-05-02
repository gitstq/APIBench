"""
终端实时仪表盘（TUI）

使用rich库（可选）实现实时进度显示。
如果rich不可用，降级为简单文本输出。
"""

import sys
import threading
import time
from typing import Any, Dict, Optional

# 尝试导入rich
try:
    from rich.console import Console
    from rich.live import Live
    from rich.panel import Panel
    from rich.progress import Progress, SpinnerColumn, BarColumn, TextColumn
    from rich.table import Table
    from rich.text import Text
    _RICH_AVAILABLE = True
except ImportError:
    _RICH_AVAILABLE = False


class TUI:
    """
    终端UI抽象基类。

    定义了TUI的接口，子类实现具体的显示逻辑。
    """

    def start_benchmark(
        self,
        url: str,
        method: str,
        concurrency: int,
        requests: Optional[int] = None,
        duration: Optional[float] = None,
    ) -> None:
        """开始基准测试时的显示。"""
        raise NotImplementedError

    def update_progress(self, info: Dict[str, Any]) -> None:
        """更新进度显示。"""
        raise NotImplementedError

    def finish_benchmark(self) -> None:
        """完成基准测试时的显示。"""
        raise NotImplementedError

    def show_warmup(self, count: int) -> None:
        """显示预热阶段。"""
        raise NotImplementedError

    def show_warmup_done(self) -> None:
        """显示预热完成。"""
        raise NotImplementedError

    def show_endpoint_start(self, name: str, index: int, total: int) -> None:
        """显示endpoint开始测试。"""
        raise NotImplementedError


class RichTUI(TUI):
    """
    基于rich库的终端UI。

    提供丰富的实时进度显示、表格和面板。
    """

    def __init__(self):
        """初始化RichTUI。"""
        self.console = Console()
        self._live: Optional[Live] = None
        self._progress: Optional[Progress] = None
        self._task_id: Optional[int] = None
        self._info: Dict[str, Any] = {}
        self._lock = threading.Lock()

    def start_benchmark(
        self,
        url: str,
        method: str,
        concurrency: int,
        requests: Optional[int] = None,
        duration: Optional[float] = None,
    ) -> None:
        """开始基准测试。"""
        self._info = {
            'url': url,
            'method': method,
            'concurrency': concurrency,
            'requests': requests,
            'duration': duration,
        }

        self.console.print()
        self.console.print(
            Panel(
                f"[bold cyan]{method}[/] [white]{url}[/]\n"
                f"[dim]Concurrency: {concurrency}[/]"
                + (f" | Requests: {requests}" if requests else "")
                + (f" | Duration: {duration}s" if duration else ""),
                title="[bold]APIBench[/]",
                border_style="blue",
            )
        )

        # 创建进度条
        self._progress = Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TextColumn("[progress.percentage]{task.percentage:>3.0f}%"),
            TextColumn("({task.completed}/{task.total})"),
            console=self.console,
        )

        total = requests if requests else 100
        self._task_id = self._progress.add_task("Running...", total=total)

        self._live = Live(self._progress, console=self.console, refresh_per_second=4)
        self._live.start()

    def update_progress(self, info: Dict[str, Any]) -> None:
        """更新进度显示。"""
        if self._progress is None or self._task_id is None:
            return

        with self._lock:
            completed = info.get('completed', 0)
            total = info.get('total')
            progress = info.get('progress', 0)

            if total is not None:
                self._progress.update(self._task_id, completed=completed, total=total)
            else:
                # 持续时间模式，使用百分比
                current_total = self._progress.tasks[self._task_id].total
                if current_total < completed:
                    self._progress.update(self._task_id, total=completed + 100)
                self._progress.update(self._task_id, completed=completed)

            # 更新描述
            rps = info.get('rps', 0)
            elapsed = info.get('elapsed', 0)
            self._progress.update(
                self._task_id,
                description=f"[cyan]{rps:.1f}[/] req/s | [dim]{elapsed:.1f}s[/]",
            )

    def finish_benchmark(self) -> None:
        """完成基准测试。"""
        if self._live is not None:
            self._live.stop()
            self._live = None

        self.console.print("[bold green]Benchmark completed![/]")
        self.console.print()

    def show_warmup(self, count: int) -> None:
        """显示预热阶段。"""
        self.console.print(f"[yellow]Warming up ({count} requests)...[/]")

    def show_warmup_done(self) -> None:
        """显示预热完成。"""
        self.console.print("[green]Warmup complete.[/]")

    def show_endpoint_start(self, name: str, index: int, total: int) -> None:
        """显示endpoint开始测试。"""
        self.console.print()
        self.console.print(
            f"[bold cyan][{index}/{total}][/] Testing: [bold]{name}[/]"
        )


class SimpleTUI(TUI):
    """
    简单的文本TUI（rich不可用时的降级方案）。

    使用纯文本和ANSI转义码显示进度。
    """

    def __init__(self):
        """初始化SimpleTUI。"""
        self._start_time: float = 0
        self._last_print: float = 0
        self._request_count: int = 0
        self._total: Optional[int] = None

    def start_benchmark(
        self,
        url: str,
        method: str,
        concurrency: int,
        requests: Optional[int] = None,
        duration: Optional[float] = None,
    ) -> None:
        """开始基准测试。"""
        import time
        self._start_time = time.time()
        self._last_print = 0
        self._request_count = 0
        self._total = requests

        print()
        print(f"{'=' * 50}")
        print(f"  APIBench - {method} {url}")
        print(f"  Concurrency: {concurrency}", end="")
        if requests:
            print(f" | Requests: {requests}", end="")
        if duration:
            print(f" | Duration: {duration}s", end="")
        print()
        print(f"{'=' * 50}")
        print()

    def update_progress(self, info: Dict[str, Any]) -> None:
        """更新进度显示（每0.5秒更新一次）。"""
        import time
        now = time.time()

        # 限制更新频率
        if now - self._last_print < 0.5:
            return

        self._last_print = now
        completed = info.get('completed', 0)
        rps = info.get('rps', 0)
        elapsed = info.get('elapsed', 0)
        progress = info.get('progress', 0)

        # 构建进度条
        bar_width = 30
        filled = int(bar_width * progress / 100)
        bar = '=' * filled + '-' * (bar_width - filled)

        # 使用\r回到行首覆盖输出
        sys.stdout.write(f'\r  [{bar}] {progress:.0f}% | {rps:.1f} req/s | {completed} requests | {elapsed:.1f}s')
        sys.stdout.flush()

    def finish_benchmark(self) -> None:
        """完成基准测试。"""
        print()  # 换行
        print()
        print("  Benchmark completed!")
        print()

    def show_warmup(self, count: int) -> None:
        """显示预热阶段。"""
        print(f"  Warming up ({count} requests)...")

    def show_warmup_done(self) -> None:
        """显示预热完成。"""
        print("  Warmup complete.")

    def show_endpoint_start(self, name: str, index: int, total: int) -> None:
        """显示endpoint开始测试。"""
        print()
        print(f"  [{index}/{total}] Testing: {name}")


def get_tui() -> TUI:
    """
    获取合适的TUI实例。

    如果rich可用则返回RichTUI，否则返回SimpleTUI。

    Returns:
        TUI实例
    """
    if _RICH_AVAILABLE:
        return RichTUI()
    return SimpleTUI()
