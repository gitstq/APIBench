# APIBench

轻量级API性能基准测试CLI工具。

## 特性

- 零外部核心依赖（仅使用Python标准库）
- 支持多种HTTP方法（GET/POST/PUT/DELETE/PATCH）
- 并发测试（基于ThreadPoolExecutor）
- 按请求数或持续时间运行
- 预热和逐步加压（ramp-up）
- 丰富的统计指标（P95/P99/中位数/标准差等）
- 多格式报告（JSON/HTML/Markdown）
- YAML配置文件支持
- 可选rich库美化终端输出

## 安装

```bash
pip install -e .
# 或安装全部可选依赖
pip install -e ".[full]"
```

## 快速开始

```bash
# 基本用法
apibench run https://example.com -c 10 -n 100

# 指定HTTP方法和请求头
apibench run https://api.example.com/data -m POST -H "Content-Type: application/json" -b '{"key":"value"}'

# 按持续时间运行
apibench run https://example.com -c 5 -d 30s

# 使用配置文件
apibench run --config benchmark.yaml

# 生成HTML报告
apibench run https://example.com -c 10 -n 100 -f html -o report.html

# 从JSON结果生成报告
apibench report result.json --format html --output report.html
```

## 运行测试

```bash
python -m pytest tests/
```
