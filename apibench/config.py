"""
YAML配置加载器

支持YAML格式配置文件的加载、验证和解析。
当PyYAML不可用时，提供简单的fallback解析器。
"""

import os
import re
from typing import Any, Dict, List, Optional


# 尝试导入PyYAML
try:
    import yaml  # type: ignore
    _YAML_AVAILABLE = True
except ImportError:
    _YAML_AVAILABLE = False


def _simple_yaml_parse(content: str) -> Any:
    """
    简单的YAML解析器（fallback）。

    支持基本YAML语法：
    - 键值对
    - 列表（- 开头）
    - 字符串（带引号和不带引号）
    - 数字
    - 布尔值
    - null
    - 缩进层级

    Args:
        content: YAML内容字符串

    Returns:
        解析后的Python对象
    """
    lines = content.split('\n')
    return _parse_lines(lines, 0, 0)[0]


def _get_indent(line: str) -> int:
    """获取行的缩进级别。"""
    return len(line) - len(line.lstrip())


def _parse_value(value_str: str) -> Any:
    """解析单个YAML值。"""
    value_str = value_str.strip()

    if not value_str:
        return None

    # 去除行尾注释
    if '#' in value_str:
        # 简单处理：找到不在引号内的#
        in_single = False
        in_double = False
        for i, ch in enumerate(value_str):
            if ch == '"' and not in_single:
                in_double = not in_double
            elif ch == "'" and not in_double:
                in_single = not in_single
            elif ch == '#' and not in_single and not in_double:
                value_str = value_str[:i].strip()
                break

    if not value_str:
        return None

    # 字符串（带引号）
    if (value_str.startswith('"') and value_str.endswith('"')) or \
       (value_str.startswith("'") and value_str.endswith("'")):
        return value_str[1:-1]

    # 布尔值
    if value_str.lower() in ('true', 'yes', 'on'):
        return True
    if value_str.lower() in ('false', 'no', 'off'):
        return False

    # null
    if value_str.lower() in ('null', '~', ''):
        return None

    # 数字
    try:
        if '.' in value_str:
            return float(value_str)
        return int(value_str)
    except ValueError:
        pass

    # 环境变量引用 ${ENV_VAR}
    env_match = re.match(r'^\$\{(\w+)(?::(.+))?\}$', value_str)
    if env_match:
        env_name = env_match.group(1)
        default = env_match.group(2)
        return os.environ.get(env_name, default)

    # 普通字符串
    return value_str


def _parse_lines(lines: List[str], start: int, base_indent: int) -> tuple:
    """
    递归解析YAML行。

    Returns:
        (解析结果, 下一行的索引)
    """
    result: Any = None
    i = start

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # 跳过空行和注释
        if not stripped or stripped.startswith('#'):
            i += 1
            continue

        current_indent = _get_indent(line)

        # 如果缩进回到基础层级或更少，停止解析
        if current_indent < base_indent:
            break

        # 列表项
        if stripped.startswith('- '):
            if result is None:
                result = []
            elif not isinstance(result, list):
                # 混合内容，转为列表
                old = result
                result = [old]

            item_content = stripped[2:].strip()

            # 检查是否有子内容
            sub_indent = current_indent + 2  # 列表项子内容至少缩进2格
            has_sub = False
            for j in range(i + 1, len(lines)):
                next_line = lines[j].strip()
                if not next_line or next_line.startswith('#'):
                    continue
                next_indent = _get_indent(lines[j])
                if next_indent > current_indent:
                    has_sub = True
                break

            if has_sub:
                # 解析子内容
                sub_result, next_i = _parse_lines(lines, i + 1, sub_indent)
                if isinstance(sub_result, dict):
                    # 合并内联键值对
                    if item_content and ':' in item_content:
                        key, val = item_content.split(':', 1)
                        sub_result[key.strip()] = _parse_value(val.strip())
                    result.append(sub_result)
                else:
                    if item_content:
                        result.append(_parse_value(item_content))
                    else:
                        result.append(sub_result)
                i = next_i
            else:
                # 简单值或内联键值对
                if item_content and ':' in item_content:
                    # 内联字典
                    key, val = item_content.split(':', 1)
                    result.append({key.strip(): _parse_value(val.strip())})
                else:
                    result.append(_parse_value(item_content))
                i += 1

        # 键值对
        elif ':' in stripped:
            if result is None:
                result = {}
            elif not isinstance(result, dict):
                result = {'_value': result}

            colon_pos = stripped.index(':')
            key = stripped[:colon_pos].strip()
            val_str = stripped[colon_pos + 1:].strip()

            # 去除值中的注释
            if val_str and val_str.startswith('#'):
                val_str = ''

            if val_str:
                # 内联值
                result[key] = _parse_value(val_str)
                i += 1
            else:
                # 检查是否有子内容
                sub_indent = current_indent + 2
                has_sub = False
                for j in range(i + 1, len(lines)):
                    next_stripped = lines[j].strip()
                    if not next_stripped or next_stripped.startswith('#'):
                        continue
                    next_indent = _get_indent(lines[j])
                    if next_indent > current_indent:
                        has_sub = True
                    break

                if has_sub:
                    sub_result, next_i = _parse_lines(lines, i + 1, sub_indent)
                    result[key] = sub_result
                    i = next_i
                else:
                    result[key] = None
                    i += 1
        else:
            i += 1

    return result, i


class Config:
    """
    APIBench配置管理类。

    支持从YAML文件加载配置，提供默认值和验证。

    Attributes:
        name: 基准测试名称
        endpoints: 端点配置列表
        settings: 全局设置
        output: 输出配置
    """

    # 默认配置值
    DEFAULTS = {
        'concurrency': 1,
        'requests': 100,
        'duration': None,
        'timeout': 30,
        'warmup': 0,
        'method': 'GET',
        'headers': {},
        'body': None,
        'ramp_up': 0,
    }

    def __init__(self, config_dict: Optional[Dict[str, Any]] = None):
        """
        初始化配置。

        Args:
            config_dict: 配置字典，如果为None则使用默认值
        """
        self._raw = config_dict or {}
        self.name: str = self._raw.get('name', 'APIBench Test')
        self.endpoints: List[Dict[str, Any]] = self._raw.get('endpoints', [])
        self.settings: Dict[str, Any] = self._raw.get('settings', {})
        self.output: Dict[str, Any] = self._raw.get('output', {})

        # 应用默认值到settings
        for key, default in self.DEFAULTS.items():
            if key not in self.settings:
                self.settings[key] = default

    @classmethod
    def from_yaml(cls, filepath: str) -> "Config":
        """
        从YAML文件加载配置。

        优先使用PyYAML，不可用时使用内置的简单解析器。

        Args:
            filepath: YAML文件路径

        Returns:
            Config实例

        Raises:
            FileNotFoundError: 文件不存在
            ValueError: 配置格式错误
        """
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"配置文件不存在: {filepath}")

        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()

        # 处理环境变量引用
        content = cls._resolve_env_vars(content)

        if _YAML_AVAILABLE:
            config_dict = yaml.safe_load(content)
        else:
            config_dict = _simple_yaml_parse(content)

        if not isinstance(config_dict, dict):
            raise ValueError("配置文件根元素必须是字典/映射")

        return cls(config_dict)

    @classmethod
    def _resolve_env_vars(cls, content: str) -> str:
        """
        解析内容中的环境变量引用。

        支持 ${ENV_VAR} 和 ${ENV_VAR:default} 语法。

        Args:
            content: 原始内容

        Returns:
            替换环境变量后的内容
        """
        def replace_env(match):
            env_name = match.group(1)
            default = match.group(2)
            value = os.environ.get(env_name)
            if value is not None:
                return value
            if default is not None:
                return default
            return match.group(0)  # 保留原样

        return re.sub(r'\$\{(\w+)(?::([^}]*))?\}', replace_env, content)

    def validate(self) -> List[str]:
        """
        验证配置是否合法。

        Returns:
            错误消息列表，空列表表示验证通过
        """
        errors = []

        # 验证endpoints
        if not self.endpoints:
            errors.append("至少需要定义一个endpoint")

        for i, ep in enumerate(self.endpoints):
            if not isinstance(ep, dict):
                errors.append(f"endpoint[{i}] 必须是字典")
                continue

            if 'url' not in ep:
                errors.append(f"endpoint[{i}] 缺少 'url' 字段")

            if 'method' in ep:
                method = ep['method'].upper()
                if method not in ('GET', 'POST', 'PUT', 'DELETE', 'PATCH', 'HEAD', 'OPTIONS'):
                    errors.append(f"endpoint[{i}] 不支持的HTTP方法: {method}")

        # 验证settings
        if self.settings.get('concurrency', 0) < 1:
            errors.append("concurrency 必须大于 0")

        if self.settings.get('requests', 0) < 1 and not self.settings.get('duration'):
            errors.append("必须指定 requests 或 duration")

        if self.settings.get('timeout', 0) < 1:
            errors.append("timeout 必须大于 0")

        if self.settings.get('warmup', 0) < 0:
            errors.append("warmup 不能为负数")

        return errors

    def get_endpoint_config(self, index: int = 0) -> Dict[str, Any]:
        """
        获取指定endpoint的完整配置（合并全局settings）。

        Args:
            index: endpoint索引

        Returns:
            合并后的配置字典
        """
        if index >= len(self.endpoints):
            raise IndexError(f"endpoint索引越界: {index} (共{len(self.endpoints)}个)")

        ep = self.endpoints[index].copy()
        merged = self.settings.copy()

        # endpoint配置覆盖全局配置
        for key in ('method', 'headers', 'body', 'timeout'):
            if key in ep:
                merged[key] = ep[key]

        merged['url'] = ep['url']
        merged['name'] = ep.get('name', f"Endpoint {index + 1}")

        return merged

    def to_dict(self) -> Dict[str, Any]:
        """
        将配置转换为字典。

        Returns:
            配置字典
        """
        return {
            'name': self.name,
            'endpoints': self.endpoints,
            'settings': self.settings,
            'output': self.output,
        }
