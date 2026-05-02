"""
HTTP客户端模块

基于urllib.request实现的HTTP客户端，零外部依赖。
支持连接池复用、自定义headers/body、超时控制等。
"""

import ssl
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any, Dict, Optional
from urllib.parse import urlencode


@dataclass
class RequestResult:
    """
    单个HTTP请求的结果。

    Attributes:
        success: 请求是否成功（无网络级异常）
        status_code: HTTP状态码（失败时为0）
        response_time: 响应时间（秒）
        response_size: 响应体大小（字节）
        error: 错误信息（失败时）
        timestamp: 请求发起时间戳
        url: 请求的URL
        method: HTTP方法
    """
    success: bool = False
    status_code: int = 0
    response_time: float = 0.0
    response_size: int = 0
    error: str = ""
    timestamp: float = 0.0
    url: str = ""
    method: str = "GET"

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典。"""
        return {
            'success': self.success,
            'status_code': self.status_code,
            'response_time': self.response_time,
            'response_size': self.response_size,
            'error': self.error,
            'timestamp': self.timestamp,
            'url': self.url,
            'method': self.method,
        }


class HTTPClient:
    """
    基于urllib的HTTP客户端。

    支持连接复用、多种HTTP方法、自定义请求头和请求体。

    用法:
        client = HTTPClient(timeout=10)
        result = client.request('GET', 'https://example.com')
    """

    # 支持的HTTP方法
    SUPPORTED_METHODS = ('GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS')

    def __init__(
        self,
        timeout: float = 30.0,
        headers: Optional[Dict[str, str]] = None,
        ssl_verify: bool = True,
        max_retries: int = 0,
    ):
        """
        初始化HTTP客户端。

        Args:
            timeout: 超时时间（秒）
            headers: 默认请求头
            ssl_verify: 是否验证SSL证书
            max_retries: 最大重试次数
        """
        self.timeout = timeout
        self.default_headers = headers or {}
        self.ssl_verify = ssl_verify
        self.max_retries = max_retries

        # 创建OpenerDirector用于连接复用
        self._opener = self._create_opener()

    def _create_opener(self) -> urllib.request.OpenerDirector:
        """
        创建配置好的OpenerDirector。

        Returns:
            配置好的OpenerDirector实例
        """
        opener = urllib.request.build_opener()

        if not self.ssl_verify:
            # 创建不验证SSL的上下文
            ctx = ssl.create_default_context()
            ctx.check_hostname = False
            ctx.verify_mode = ssl.CERT_NONE
            opener.add_handler(urllib.request.HTTPSHandler(context=ctx))

        return opener

    def request(
        self,
        method: str,
        url: str,
        headers: Optional[Dict[str, str]] = None,
        body: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> RequestResult:
        """
        发送HTTP请求。

        Args:
            method: HTTP方法
            url: 请求URL
            headers: 请求头（覆盖默认值）
            body: 请求体
            timeout: 超时时间（覆盖默认值）

        Returns:
            RequestResult请求结果
        """
        method = method.upper()
        if method not in self.SUPPORTED_METHODS:
            return RequestResult(
                success=False,
                error=f"不支持的HTTP方法: {method}",
                url=url,
                method=method,
                timestamp=time.time(),
            )

        # 合并请求头
        merged_headers = {**self.default_headers}
        if headers:
            merged_headers.update(headers)

        # 编码请求体
        data: Optional[bytes] = None
        if body is not None:
            data = body.encode('utf-8') if isinstance(body, str) else body
            # 如果没有显式设置Content-Type，默认为application/json
            if 'Content-Type' not in merged_headers:
                merged_headers['Content-Type'] = 'application/json'

        # 构建Request对象
        req = urllib.request.Request(url, data=data, method=method)
        for key, value in merged_headers.items():
            req.add_header(key, value)

        # 设置User-Agent（如果没有）
        if 'User-Agent' not in merged_headers:
            req.add_header('User-Agent', 'APIBench/1.0')

        actual_timeout = timeout if timeout is not None else self.timeout
        timestamp = time.time()

        # 带重试的请求执行
        last_error = ""
        for attempt in range(self.max_retries + 1):
            try:
                start_time = time.perf_counter()
                response = self._opener.open(req, timeout=actual_timeout)
                elapsed = time.perf_counter() - start_time

                # 读取响应体
                response_body = response.read()
                response_size = len(response_body)

                return RequestResult(
                    success=True,
                    status_code=response.status,
                    response_time=elapsed,
                    response_size=response_size,
                    timestamp=timestamp,
                    url=url,
                    method=method,
                )

            except urllib.error.HTTPError as e:
                elapsed = time.perf_counter() - start_time
                # HTTP错误（4xx, 5xx）仍然记录为成功请求（有响应）
                response_size = 0
                try:
                    response_body = e.read()
                    response_size = len(response_body)
                except Exception:
                    pass

                return RequestResult(
                    success=True,
                    status_code=e.code,
                    response_time=elapsed,
                    response_size=response_size,
                    error=f"HTTP {e.code}: {e.reason}",
                    timestamp=timestamp,
                    url=url,
                    method=method,
                )

            except urllib.error.URLError as e:
                elapsed = time.perf_counter() - start_time
                last_error = f"URL错误: {e.reason}"

                # 连接相关错误可以重试
                if attempt < self.max_retries:
                    time.sleep(0.1 * (attempt + 1))
                    continue

                return RequestResult(
                    success=False,
                    response_time=elapsed,
                    error=last_error,
                    timestamp=timestamp,
                    url=url,
                    method=method,
                )

            except TimeoutError:
                elapsed = time.perf_counter() - start_time
                last_error = f"请求超时 ({actual_timeout}s)"

                if attempt < self.max_retries:
                    continue

                return RequestResult(
                    success=False,
                    response_time=elapsed,
                    error=last_error,
                    timestamp=timestamp,
                    url=url,
                    method=method,
                )

            except Exception as e:
                elapsed = time.perf_counter() - start_time
                last_error = f"请求异常: {type(e).__name__}: {e}"

                if attempt < self.max_retries:
                    time.sleep(0.1 * (attempt + 1))
                    continue

                return RequestResult(
                    success=False,
                    response_time=elapsed,
                    error=last_error,
                    timestamp=timestamp,
                    url=url,
                    method=method,
                )

        # 不应该到达这里
        return RequestResult(
            success=False,
            error=last_error,
            timestamp=timestamp,
            url=url,
            method=method,
        )

    def get(self, url: str, **kwargs: Any) -> RequestResult:
        """发送GET请求。"""
        return self.request('GET', url, **kwargs)

    def post(self, url: str, body: Optional[str] = None, **kwargs: Any) -> RequestResult:
        """发送POST请求。"""
        return self.request('POST', url, body=body, **kwargs)

    def put(self, url: str, body: Optional[str] = None, **kwargs: Any) -> RequestResult:
        """发送PUT请求。"""
        return self.request('PUT', url, body=body, **kwargs)

    def delete(self, url: str, **kwargs: Any) -> RequestResult:
        """发送DELETE请求。"""
        return self.request('DELETE', url, **kwargs)

    def patch(self, url: str, body: Optional[str] = None, **kwargs: Any) -> RequestResult:
        """发送PATCH请求。"""
        return self.request('PATCH', url, body=body, **kwargs)
