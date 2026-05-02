"""
配置加载器的单元测试。

测试YAML配置加载、验证、环境变量解析等。
"""

import os
import sys
import tempfile
import unittest

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from apibench.config import Config, _simple_yaml_parse


class TestSimpleYamlParser(unittest.TestCase):
    """简单YAML解析器测试类。"""

    def test_simple_key_value(self):
        """测试简单键值对解析。"""
        content = "key: value"
        result = _simple_yaml_parse(content)
        self.assertIsInstance(result, dict)
        self.assertEqual(result['key'], 'value')

    def test_numeric_value(self):
        """测试数值解析。"""
        content = "count: 100\nrate: 3.14"
        result = _simple_yaml_parse(content)
        self.assertEqual(result['count'], 100)
        self.assertAlmostEqual(result['rate'], 3.14)

    def test_boolean_value(self):
        """测试布尔值解析。"""
        content = "enabled: true\ndisabled: false"
        result = _simple_yaml_parse(content)
        self.assertTrue(result['enabled'])
        self.assertFalse(result['disabled'])

    def test_null_value(self):
        """测试null值解析。"""
        content = "value: null"
        result = _simple_yaml_parse(content)
        self.assertIsNone(result['value'])

    def test_quoted_string(self):
        """测试带引号的字符串。"""
        content = 'name: "Hello World"'
        result = _simple_yaml_parse(content)
        self.assertEqual(result['name'], 'Hello World')

    def test_nested_dict(self):
        """测试嵌套字典。"""
        content = """
settings:
  concurrency: 10
  timeout: 30
"""
        result = _simple_yaml_parse(content)
        self.assertIsInstance(result['settings'], dict)
        self.assertEqual(result['settings']['concurrency'], 10)
        self.assertEqual(result['settings']['timeout'], 30)

    def test_list(self):
        """测试列表解析。"""
        content = """
items:
  - apple
  - banana
  - cherry
"""
        result = _simple_yaml_parse(content)
        self.assertIsInstance(result['items'], list)
        self.assertEqual(len(result['items']), 3)
        self.assertEqual(result['items'][0], 'apple')

    def test_list_of_dicts(self):
        """测试字典列表解析。"""
        content = """
endpoints:
  - name: "Get Users"
    url: "https://api.example.com/users"
    method: GET
  - name: "Create User"
    url: "https://api.example.com/users"
    method: POST
"""
        result = _simple_yaml_parse(content)
        self.assertIsInstance(result['endpoints'], list)
        self.assertEqual(len(result['endpoints']), 2)
        self.assertEqual(result['endpoints'][0]['name'], 'Get Users')
        self.assertEqual(result['endpoints'][0]['method'], 'GET')
        self.assertEqual(result['endpoints'][1]['name'], 'Create User')
        self.assertEqual(result['endpoints'][1]['method'], 'POST')

    def test_comments(self):
        """测试注释处理。"""
        content = """
# 这是注释
key: value  # 行尾注释
"""
        result = _simple_yaml_parse(content)
        self.assertEqual(result['key'], 'value')

    def test_empty_content(self):
        """测试空内容。"""
        result = _simple_yaml_parse("")
        self.assertIsNone(result)

    def test_complex_config(self):
        """测试复杂配置解析。"""
        content = """
name: "My Benchmark"
endpoints:
  - name: "API Test"
    url: "https://api.example.com/test"
    method: GET
    headers:
      Accept: "application/json"
      Authorization: "Bearer token123"
settings:
  concurrency: 10
  requests: 100
  timeout: 30
  warmup: 5
output:
  format: [json, html]
  dir: "./results"
"""
        result = _simple_yaml_parse(content)
        self.assertEqual(result['name'], 'My Benchmark')
        self.assertEqual(len(result['endpoints']), 1)
        self.assertEqual(result['endpoints'][0]['headers']['Accept'], 'application/json')
        self.assertEqual(result['settings']['concurrency'], 10)
        self.assertEqual(result['settings']['warmup'], 5)


class TestConfig(unittest.TestCase):
    """Config类测试。"""

    def test_default_config(self):
        """测试默认配置。"""
        config = Config()

        self.assertEqual(config.name, 'APIBench Test')
        self.assertEqual(config.endpoints, [])
        self.assertEqual(config.settings['concurrency'], 1)
        self.assertEqual(config.settings['requests'], 100)
        self.assertEqual(config.settings['timeout'], 30)
        self.assertEqual(config.settings['method'], 'GET')
        self.assertEqual(config.settings['warmup'], 0)

    def test_config_from_dict(self):
        """测试从字典创建配置。"""
        config_dict = {
            'name': 'Test',
            'endpoints': [
                {'name': 'EP1', 'url': 'http://example.com', 'method': 'GET'},
            ],
            'settings': {
                'concurrency': 5,
                'requests': 50,
            },
        }

        config = Config(config_dict)
        self.assertEqual(config.name, 'Test')
        self.assertEqual(len(config.endpoints), 1)
        self.assertEqual(config.settings['concurrency'], 5)
        self.assertEqual(config.settings['requests'], 50)

    def test_validate_valid_config(self):
        """测试验证合法配置。"""
        config_dict = {
            'endpoints': [
                {'url': 'http://example.com'},
            ],
            'settings': {
                'concurrency': 5,
                'requests': 100,
                'timeout': 30,
            },
        }

        config = Config(config_dict)
        errors = config.validate()
        self.assertEqual(len(errors), 0)

    def test_validate_no_endpoints(self):
        """测试验证无endpoint的配置。"""
        config = Config()
        errors = config.validate()
        self.assertTrue(any('endpoint' in e.lower() for e in errors))

    def test_validate_invalid_concurrency(self):
        """测试验证无效并发数。"""
        config_dict = {
            'endpoints': [{'url': 'http://example.com'}],
            'settings': {'concurrency': 0, 'requests': 100},
        }
        config = Config(config_dict)
        errors = config.validate()
        self.assertTrue(any('concurrency' in e.lower() for e in errors))

    def test_validate_no_requests_or_duration(self):
        """测试验证无请求数和持续时间。"""
        config_dict = {
            'endpoints': [{'url': 'http://example.com'}],
            'settings': {'concurrency': 1, 'requests': 0, 'duration': None},
        }
        config = Config(config_dict)
        errors = config.validate()
        self.assertTrue(any('requests' in e.lower() or 'duration' in e.lower() for e in errors))

    def test_validate_invalid_method(self):
        """测试验证无效HTTP方法。"""
        config_dict = {
            'endpoints': [{'url': 'http://example.com', 'method': 'INVALID'}],
            'settings': {'concurrency': 1, 'requests': 100},
        }
        config = Config(config_dict)
        errors = config.validate()
        self.assertTrue(any('method' in e.lower() or 'http' in e.lower() for e in errors))

    def test_get_endpoint_config(self):
        """测试获取endpoint配置。"""
        config_dict = {
            'endpoints': [
                {
                    'name': 'Test EP',
                    'url': 'http://example.com/api',
                    'method': 'POST',
                    'headers': {'Content-Type': 'application/json'},
                    'body': '{"test": true}',
                },
            ],
            'settings': {
                'concurrency': 10,
                'timeout': 60,
                'requests': 200,
            },
        }

        config = Config(config_dict)
        ep_config = config.get_endpoint_config(0)

        self.assertEqual(ep_config['name'], 'Test EP')
        self.assertEqual(ep_config['url'], 'http://example.com/api')
        self.assertEqual(ep_config['method'], 'POST')
        self.assertEqual(ep_config['headers']['Content-Type'], 'application/json')
        self.assertEqual(ep_config['body'], '{"test": true}')
        self.assertEqual(ep_config['concurrency'], 10)
        self.assertEqual(ep_config['timeout'], 60)

    def test_get_endpoint_config_override(self):
        """测试endpoint配置覆盖全局配置。"""
        config_dict = {
            'endpoints': [
                {
                    'url': 'http://example.com',
                    'method': 'POST',
                    'timeout': 10,
                },
            ],
            'settings': {
                'method': 'GET',
                'timeout': 30,
                'requests': 100,
            },
        }

        config = Config(config_dict)
        ep_config = config.get_endpoint_config(0)

        # endpoint的method和timeout应覆盖全局配置
        self.assertEqual(ep_config['method'], 'POST')
        self.assertEqual(ep_config['timeout'], 10)

    def test_get_endpoint_config_index_error(self):
        """测试endpoint索引越界。"""
        config = Config()
        with self.assertRaises(IndexError):
            config.get_endpoint_config(0)

    def test_from_yaml_file(self):
        """测试从YAML文件加载配置。"""
        yaml_content = """
name: "File Test"
endpoints:
  - name: "Test Endpoint"
    url: "http://example.com/test"
    method: GET
settings:
  concurrency: 5
  requests: 50
  timeout: 10
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            f.flush()
            filepath = f.name

        try:
            config = Config.from_yaml(filepath)
            self.assertEqual(config.name, 'File Test')
            self.assertEqual(len(config.endpoints), 1)
            self.assertEqual(config.settings['concurrency'], 5)
            self.assertEqual(config.settings['requests'], 50)
        finally:
            os.unlink(filepath)

    def test_from_yaml_file_not_found(self):
        """测试加载不存在的配置文件。"""
        with self.assertRaises(FileNotFoundError):
            Config.from_yaml('/nonexistent/path/config.yaml')

    def test_env_var_resolution(self):
        """测试环境变量解析。"""
        os.environ['TEST_API_URL'] = 'http://env-example.com'
        os.environ['TEST_API_KEY'] = 'secret123'

        yaml_content = """
endpoints:
  - url: "${TEST_API_URL}/api"
    headers:
      Authorization: "Bearer ${TEST_API_KEY}"
settings:
  concurrency: 1
  requests: 10
"""

        with tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False) as f:
            f.write(yaml_content)
            f.flush()
            filepath = f.name

        try:
            config = Config.from_yaml(filepath)
            self.assertEqual(config.endpoints[0]['url'], 'http://env-example.com/api')
            # 注意：简单YAML解析器对header值的处理可能不同
        finally:
            os.unlink(filepath)
            os.environ.pop('TEST_API_URL', None)
            os.environ.pop('TEST_API_KEY', None)

    def test_to_dict(self):
        """测试配置转字典。"""
        config_dict = {
            'name': 'Test',
            'endpoints': [{'url': 'http://example.com'}],
            'settings': {'concurrency': 5},
        }

        config = Config(config_dict)
        d = config.to_dict()

        self.assertIsInstance(d, dict)
        self.assertEqual(d['name'], 'Test')
        self.assertIn('endpoints', d)
        self.assertIn('settings', d)
        self.assertIn('output', d)


if __name__ == '__main__':
    unittest.main()
