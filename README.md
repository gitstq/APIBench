<p align="center">
  <img src="https://img.shields.io/badge/version-v1.0.0-blue.svg" alt="Version" />
  <img src="https://img.shields.io/badge/python-3.8+-green.svg" alt="Python" />
  <img src="https://img.shields.io/badge/license-MIT-orange.svg" alt="License" />
  <img src="https://img.shields.io/badge/dependencies-zero_core-red.svg" alt="Zero Dependencies" />
  <img src="https://img.shields.io/badge/tests-57%20passed-success.svg" alt="Tests" />
</p>

<h1 align="center">⚡ APIBench</h1>

<p align="center">
  <strong>轻量级 API 性能基准测试 CLI 工具</strong><br/>
  <em>零核心依赖 · 并发测试 · 实时仪表盘 · 多格式报告</em>
</p>

<p align="center">
  <a href="#-项目介绍">简体中文</a> ·
  <a href="#-簡介">繁體中文</a> ·
  <a href="#-introduction">English</a>
</p>

---

<a id="-项目介绍"></a>

## 🎉 项目介绍

**APIBench** 是一款专为开发者打造的轻量级 API 性能基准测试命令行工具。它可以帮助你快速评估 REST API 的性能表现，包括响应延迟、吞吐量、并发处理能力等关键指标。

### 💡 灵感来源

在日常开发中，我们经常需要验证 API 的性能表现——无论是评估新接口的响应速度、对比不同实现的性能差异，还是在上线前进行压力测试。然而，市面上现有的工具要么过于笨重（需要安装大量依赖），要么功能过于复杂（学习成本高），要么是商业软件（价格昂贵）。

**APIBench** 的诞生正是为了解决这个痛点：**一个开箱即用、零配置、零核心依赖的 API 基准测试工具**。

### 🌟 自研差异化亮点

- **🚫 零核心依赖**：仅使用 Python 标准库（urllib、concurrent.futures），无需安装任何第三方包即可运行
- **📄 YAML 驱动**：通过配置文件定义复杂的测试场景，支持多端点、自定义参数
- **📊 多格式报告**：一键生成 JSON / HTML（内联图表）/ Markdown 三种格式的精美报告
- **🖥️ 实时仪表盘**：可选 rich 库提供实时 TUI 进度展示
- **⚡ 双模式运行**：支持按请求数量或持续时间两种测试模式
- **🔧 预热 & 加压**：内置 warmup 预热和 ramp-up 逐步加压功能

---

<a id="-核心特性"></a>

## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🚀 **并发测试** | 基于 `ThreadPoolExecutor` 实现多线程并发请求，模拟真实负载场景 |
| 📈 **丰富统计** | 平均值、中位数、**P95**、**P99**、标准差、吞吐量（RPS）等全方位指标 |
| 📋 **多格式报告** | **JSON**（完整数据）、**HTML**（内联 CSS 单文件带图表）、**Markdown**（表格摘要） |
| 📝 **YAML 配置** | 支持多端点定义、环境变量引用、配置验证，无需重复输入命令行参数 |
| 🔥 **预热阶段** | Warmup 机制确保测试结果不受冷启动影响 |
| 📊 **逐步加压** | Ramp-up 模式模拟真实流量增长曲线 |
| 🌐 **全方法支持** | GET / POST / PUT / DELETE / PATCH 全覆盖 |
| 🎨 **终端美化** | 可选 rich 库提供彩色表格和进度条展示 |
| 🧪 **完善测试** | **57 个单元测试**覆盖核心模块，确保代码质量 |
| 🔌 **连接复用** | 内置连接池，减少 TCP 握手开销 |

---

<a id="-快速开始"></a>

## 🚀 快速开始

### 📋 环境要求

- **Python** 3.8 或更高版本
- 无需其他核心依赖（纯标准库运行）

### 📦 安装

```bash
# 克隆仓库
git clone https://github.com/gitstq/APIBench.git
cd APIBench

# 开发模式安装（推荐）
pip install -e .

# 安装全部可选依赖（rich 美化 + pyyaml 增强）
pip install -e ".[full]"
```

### ⚡ 一键运行

```bash
# 基础用法：对目标 URL 发送 100 个并发请求（10 并发）
python -m apibench run https://httpbin.org/get -C 10 -n 100

# 指定 HTTP 方法和请求体
python -m apibench run https://httpbin.org/post -m POST \
  -H "Content-Type: application/json" \
  -b '{"key": "value"}' \
  -C 5 -n 50

# 按持续时间运行（持续 30 秒）
python -m apibench run https://httpbin.org/get -C 20 -d 30s

# 使用 YAML 配置文件
python -m apibench run --config examples/example_config.yaml

# 生成 HTML 报告
python -m apibench run https://httpbin.org/get -C 10 -n 100 -f html -o report.html

# 从已有 JSON 结果生成报告
python -m apibench report result.json --format html --output report.html
```

---

<a id="-详细使用指南"></a>

## 📖 详细使用指南

### 🎯 命令行参数

```
usage: apibench run <url> [options]

必需参数:
  url                    目标 API 地址（使用 --config 时可省略）

并发控制:
  -C, --concurrency      并发线程数（默认: 10）
  -n, --requests         总请求数量
  -d, --duration         持续运行时间（如 30s, 2m）
  --warmup               预热请求数量（默认: 0）
  --ramp-up              逐步加压时间（如 10s）

请求配置:
  -m, --method           HTTP 方法（GET/POST/PUT/DELETE/PATCH，默认: GET）
  -H, --header           自定义请求头（可多次使用）
  -b, --body             请求体内容
  --timeout              单个请求超时时间（秒，默认: 30）

输出配置:
  -f, --format           报告格式：json / html / markdown / terminal（默认: terminal）
  -o, --output           输出文件路径
  --config               YAML 配置文件路径
```

### 📝 YAML 配置文件

```yaml
# examples/example_config.yaml
name: "API 性能基准测试"

endpoints:
  - name: "获取用户列表"
    url: "https://jsonplaceholder.typicode.com/users"
    method: GET
    headers:
      Accept: "application/json"

  - name: "创建文章"
    url: "https://jsonplaceholder.typicode.com/posts"
    method: POST
    headers:
      Content-Type: "application/json"
    body: '{"title": "测试", "body": "内容", "userId": 1}'

settings:
  concurrency: 10        # 并发数
  requests: 100          # 总请求数
  duration: 30s          # 持续时间（与 requests 二选一）
  timeout: 10s           # 超时时间
  warmup: 5              # 预热请求数
  ramp-up: 5s            # 加压时间

output:
  format: [json, html, markdown]
  dir: "./results"
```

### 📊 报告示例

**终端输出：**
```
╭─────────────────── APIBench Benchmark Results ───────────────────╮
│                                                                   │
│  Target:      https://httpbin.org/get                             │
│  Method:      GET                                                 │
│  Concurrency: 10                                                  │
│  Duration:    2.35s                                               │
│                                                                   │
│  ─── 请求统计 ─────────────────────────────────────────────────── │
│  总请求数:     100                                                │
│  成功:         100  (100.0%)                                      │
│  失败:         0    (0.0%)                                        │
│                                                                   │
│  ─── 响应时间 (ms) ────────────────────────────────────────────── │
│  最小值:       45.2                                               │
│  平均值:       78.5                                               │
│  中位数:       72.3                                               │
│  P95:          132.7                                              │
│  P99:          189.4                                              │
│  最大值:       234.1                                              │
│  标准差:       28.6                                               │
│                                                                   │
│  ─── 吞吐量 ──────────────────────────────────────────────────── │
│  RPS:          42.55 req/s                                        │
│                                                                   │
╰───────────────────────────────────────────────────────────────────╯
```

---

<a id="-设计思路与迭代规划"></a>

## 💡 设计思路与迭代规划

### 🏗️ 设计理念

1. **极简主义**：核心功能零外部依赖，`pip install` 后即可使用，不引入任何环境陷阱
2. **渐进增强**：基础功能用标准库实现，高级功能（美化终端、增强 YAML 解析）作为可选依赖
3. **开发者友好**：清晰的 CLI 输出、详细的错误提示、完善的文档和测试

### 🔧 技术选型

| 模块 | 技术方案 | 选型原因 |
|------|---------|---------|
| HTTP 客户端 | `urllib.request` | 标准库内置，零依赖 |
| 并发引擎 | `concurrent.futures` | 标准库内置，API 简洁 |
| CLI 框架 | `argparse` | 标准库内置，功能完善 |
| 终端美化 | `rich`（可选） | 社区最活跃的终端美化库 |
| 配置格式 | YAML | 人类可读，适合复杂配置 |

### 🗺️ 后续迭代计划

- [ ] **v1.1** - WebSocket 协议支持
- [ ] **v1.2** - 分布式测试模式（多节点协同）
- [ ] **v1.3** - 历史结果对比与趋势分析
- [ ] **v2.0** - Web UI 管理界面
- [ ] **v2.1** - CI/CD 集成插件（GitHub Actions / GitLab CI）

---

<a id="-打包与部署指南"></a>

## 📦 打包与部署指南

### 🔧 本地开发

```bash
# 安装开发依赖
pip install -e ".[full]"

# 运行测试
python -m unittest discover tests/ -v

# 代码格式检查
python -m flake8 apibench/
```

### 📦 构建 PyPI 包

```bash
# 安装构建工具
pip install build

# 构建 sdist 和 wheel
python -m build

# 产物位于 dist/ 目录
ls dist/
```

### 🐳 Docker 部署

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install -e ".[full]"
ENTRYPOINT ["python", "-m", "apibench"]
```

```bash
docker build -t apibench .
docker run --rm apibench run https://httpbin.org/get -C 10 -n 100
```

### 🖥️ 兼容环境

| 环境 | 最低版本 | 推荐版本 |
|------|---------|---------|
| Python | 3.8 | 3.11+ |
| 操作系统 | Windows 10 / macOS 10.15 / Ubuntu 20.04 | 最新稳定版 |
| 可选: rich | 13.0+ | 最新版 |
| 可选: pyyaml | 6.0+ | 最新版 |

---

<a id="-贡献指南"></a>

## 🤝 贡献指南

我们欢迎所有形式的贡献！无论是提交 Bug、改进文档，还是开发新功能。

### 📋 提交规范

请遵循 **Angular 提交规范**：

```
feat: 新增功能
fix: 修复问题
docs: 文档更新
refactor: 代码重构
test: 测试相关
chore: 构建/工具相关
```

### 🔄 贡献流程

1. **Fork** 本仓库
2. 创建特性分支：`git checkout -b feature/your-feature`
3. 提交更改：`git commit -m "feat: add your feature"`
4. 推送分支：`git push origin feature/your-feature`
5. 提交 **Pull Request**

### 🐛 Issue 反馈

请使用 [GitHub Issues](https://github.com/gitstq/APIBench/issues) 提交 Bug 或功能建议，提交时请包含：

- 问题描述 / 功能需求描述
- 复现步骤（针对 Bug）
- 运行环境信息（Python 版本、操作系统）
- 期望行为 vs 实际行为

---

<a id="-开源协议说明"></a>

## 📄 开源协议

本项目基于 **MIT 协议** 开源，详见 [LICENSE](LICENSE) 文件。

> MIT 协议允许自由使用、复制、修改、合并、发布、分发、再授权和/或销售本软件，唯一的要求是保留版权声明和许可声明。

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>

---

<a id="-簡介"></a>

<h1 align="center">⚡ APIBench</h1>

<p align="center">
  <strong>輕量級 API 效能基準測試 CLI 工具</strong><br/>
  <em>零核心依賴 · 並發測試 · 即時儀表板 · 多格式報告</em>
</p>

## 🎉 簡介

**APIBench** 是一款專為開發者打造的輕量級 API 效能基準測試命令列工具。它可以幫助你快速評估 REST API 的效能表現，包括回應延遲、吞吐量、並發處理能力等關鍵指標。

### 💡 靈感來源

在日常開發中，我們經常需要驗證 API 的效能表現——無論是評估新介面的回應速度、對比不同實作的效能差異，還是在上線前進行壓力測試。然而，市面上現有的工具要麼過於笨重（需要安裝大量依賴），要麼功能過於複雜（學習成本高），要麼是商業軟體（價格昂貴）。

**APIBench** 的誕生正是為了解決這個痛點：**一個開箱即用、零配置、零核心依賴的 API 基準測試工具**。

### 🌟 自研差異化亮點

- **🚫 零核心依賴**：僅使用 Python 標準庫（urllib、concurrent.futures），無需安裝任何第三方套件即可運行
- **📄 YAML 驅動**：透過設定檔定義複雜的測試場景，支援多端點、自訂參數
- **📊 多格式報告**：一鍵產生 JSON / HTML（內嵌圖表）/ Markdown 三種格式的精美報告
- **🖥️ 即時儀表板**：可選 rich 函式庫提供即時 TUI 進度展示
- **⚡ 雙模式運行**：支援按請求數量或持續時間兩種測試模式
- **🔧 預熱 & 加壓**：內建 warmup 預熱和 ramp-up 逐步加壓功能

---

## ✨ 核心特性

| 特性 | 描述 |
|------|------|
| 🚀 **並發測試** | 基於 `ThreadPoolExecutor` 實現多執行緒並發請求，模擬真實負載場景 |
| 📈 **豐富統計** | 平均值、中位數、**P95**、**P99**、標準差、吞吐量（RPS）等全方位指標 |
| 📋 **多格式報告** | **JSON**（完整資料）、**HTML**（內嵌 CSS 單檔案帶圖表）、**Markdown**（表格摘要） |
| 📝 **YAML 設定** | 支援多端點定義、環境變數引用、設定驗證，無需重複輸入命令列參數 |
| 🔥 **預熱階段** | Warmup 機制確保測試結果不受冷啟動影響 |
| 📊 **逐步加壓** | Ramp-up 模式模擬真實流量增長曲線 |
| 🌐 **全方法支援** | GET / POST / PUT / DELETE / PATCH 全覆蓋 |
| 🎨 **終端美化** | 可選 rich 函式庫提供彩色表格和進度條展示 |
| 🧪 **完善測試** | **57 個單元測試**覆蓋核心模組，確保程式碼品質 |
| 🔌 **連線複用** | 內建連線池，減少 TCP 握手開銷 |

---

## 🚀 快速開始

### 📋 環境要求

- **Python** 3.8 或更高版本
- 無需其他核心依賴（純標準庫運行）

### 📦 安裝

```bash
# 克隆倉庫
git clone https://github.com/gitstq/APIBench.git
cd APIBench

# 開發模式安裝（推薦）
pip install -e .

# 安裝全部可選依賴（rich 美化 + pyyaml 增強）
pip install -e ".[full]"
```

### ⚡ 一鍵運行

```bash
# 基礎用法：對目標 URL 發送 100 個並發請求（10 並發）
python -m apibench run https://httpbin.org/get -C 10 -n 100

# 指定 HTTP 方法和請求體
python -m apibench run https://httpbin.org/post -m POST \
  -H "Content-Type: application/json" \
  -b '{"key": "value"}' \
  -C 5 -n 50

# 按持續時間運行（持續 30 秒）
python -m apibench run https://httpbin.org/get -C 20 -d 30s

# 使用 YAML 設定檔
python -m apibench run --config examples/example_config.yaml

# 產生 HTML 報告
python -m apibench run https://httpbin.org/get -C 10 -n 100 -f html -o report.html
```

---

## 📖 詳細使用指南

### 🎯 命令列參數

```
usage: apibench run <url> [options]

必要參數:
  url                    目標 API 位址（使用 --config 時可省略）

並發控制:
  -C, --concurrency      並發執行緒數（預設: 10）
  -n, --requests         總請求數量
  -d, --duration         持續運行時間（如 30s, 2m）
  --warmup               預熱請求數量（預設: 0）
  --ramp-up              逐步加壓時間（如 10s）

請求設定:
  -m, --method           HTTP 方法（GET/POST/PUT/DELETE/PATCH，預設: GET）
  -H, --header           自訂請求標頭（可多次使用）
  -b, --body             請求體內容
  --timeout              單個請求逾時時間（秒，預設: 30）

輸出設定:
  -f, --format           報告格式：json / html / markdown / terminal（預設: terminal）
  -o, --output           輸出檔案路徑
  --config               YAML 設定檔路徑
```

### 📝 YAML 設定檔

```yaml
name: "API 效能基準測試"

endpoints:
  - name: "取得使用者列表"
    url: "https://jsonplaceholder.typicode.com/users"
    method: GET
    headers:
      Accept: "application/json"

  - name: "建立文章"
    url: "https://jsonplaceholder.typicode.com/posts"
    method: POST
    headers:
      Content-Type: "application/json"
    body: '{"title": "測試", "body": "內容", "userId": 1}'

settings:
  concurrency: 10
  requests: 100
  duration: 30s
  timeout: 10s
  warmup: 5
  ramp-up: 5s

output:
  format: [json, html, markdown]
  dir: "./results"
```

---

## 💡 設計思路與迭代規劃

### 🏗️ 設計理念

1. **極簡主義**：核心功能零外部依賴，`pip install` 後即可使用
2. **漸進增強**：基礎功能用標準庫實現，高級功能作為可選依賴
3. **開發者友善**：清晰的 CLI 輸出、詳細的錯誤提示、完善的文件和測試

### 🗺️ 後續迭代計畫

- [ ] **v1.1** - WebSocket 協定支援
- [ ] **v1.2** - 分散式測試模式（多節點協同）
- [ ] **v1.3** - 歷史結果對比與趨勢分析
- [ ] **v2.0** - Web UI 管理介面
- [ ] **v2.1** - CI/CD 整合外掛

---

## 📦 打包與部署指南

### 🐳 Docker 部署

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install -e ".[full]"
ENTRYPOINT ["python", "-m", "apibench"]
```

### 🖥️ 相容環境

| 環境 | 最低版本 | 推薦版本 |
|------|---------|---------|
| Python | 3.8 | 3.11+ |
| 作業系統 | Windows 10 / macOS 10.15 / Ubuntu 20.04 | 最新穩定版 |

---

## 🤝 貢獻指南

我們歡迎所有形式的貢獻！

### 📋 提交規範

請遵循 **Angular 提交規範**：

```
feat: 新增功能
fix: 修復問題
docs: 文件更新
refactor: 程式碼重構
test: 測試相關
chore: 建構/工具相關
```

### 🔄 貢獻流程

1. **Fork** 本倉庫
2. 建立特性分支：`git checkout -b feature/your-feature`
3. 提交變更：`git commit -m "feat: add your feature"`
4. 推送分支：`git push origin feature/your-feature`
5. 提交 **Pull Request**

---

## 📄 開源協議

本專案基於 **MIT 協議** 開源，詳見 [LICENSE](LICENSE) 檔案。

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>

---

<a id="-introduction"></a>

<h1 align="center">⚡ APIBench</h1>

<p align="center">
  <strong>Lightweight API Performance Benchmarking CLI</strong><br/>
  <em>Zero Core Dependencies · Concurrent Testing · Real-time Dashboard · Multi-format Reports</em>
</p>

## 🎉 Introduction

**APIBench** is a lightweight API performance benchmarking command-line tool built for developers. It helps you quickly evaluate REST API performance, including response latency, throughput, and concurrency handling capabilities.

### 💡 Inspiration

In daily development, we frequently need to verify API performance — whether evaluating response speed of new endpoints, comparing performance across implementations, or stress testing before deployment. However, existing tools are either too heavy (requiring many dependencies), too complex (steep learning curve), or commercial (expensive).

**APIBench** was born to solve this pain point: **an out-of-the-box, zero-config, zero-core-dependency API benchmarking tool**.

### 🌟 Differentiation Highlights

- **🚫 Zero Core Dependencies** — Uses only Python standard library (urllib, concurrent.futures), no third-party packages required
- **📄 YAML-Driven** — Define complex test scenarios via config files with multi-endpoint support
- **📊 Multi-format Reports** — Generate **JSON** / **HTML** (inline charts) / **Markdown** reports with one command
- **🖥️ Real-time Dashboard** — Optional rich library for live TUI progress display
- **⚡ Dual Mode** — Run by request count or duration
- **🔧 Warmup & Ramp-up** — Built-in warmup phase and gradual ramp-up mode

---

## ✨ Core Features

| Feature | Description |
|---------|-------------|
| 🚀 **Concurrent Testing** | Multi-threaded concurrent requests via `ThreadPoolExecutor` to simulate real load |
| 📈 **Rich Statistics** | Mean, median, **P95**, **P99**, std dev, throughput (RPS), and more |
| 📋 **Multi-format Reports** | **JSON** (full data), **HTML** (self-contained with charts), **Markdown** (table summary) |
| 📝 **YAML Config** | Multi-endpoint definitions, env variable references, config validation |
| 🔥 **Warmup Phase** | Ensures test results aren't affected by cold starts |
| 📊 **Ramp-up Mode** | Simulates realistic traffic growth curves |
| 🌐 **Full HTTP Methods** | GET / POST / PUT / DELETE / PATCH support |
| 🎨 **Terminal Beautification** | Optional rich library for colored tables and progress bars |
| 🧪 **Comprehensive Tests** | **57 unit tests** covering core modules |
| 🔌 **Connection Pooling** | Built-in connection reuse to reduce TCP handshake overhead |

---

## 🚀 Quick Start

### 📋 Requirements

- **Python** 3.8 or higher
- No other core dependencies needed (pure standard library)

### 📦 Installation

```bash
# Clone the repository
git clone https://github.com/gitstq/APIBench.git
cd APIBench

# Install in development mode (recommended)
pip install -e .

# Install all optional dependencies (rich + pyyaml)
pip install -e ".[full]"
```

### ⚡ Run Your First Benchmark

```bash
# Basic usage: send 100 concurrent requests (10 concurrency)
python -m apibench run https://httpbin.org/get -C 10 -n 100

# Specify HTTP method and request body
python -m apibench run https://httpbin.org/post -m POST \
  -H "Content-Type: application/json" \
  -b '{"key": "value"}' \
  -C 5 -n 50

# Run by duration (30 seconds)
python -m apibench run https://httpbin.org/get -C 20 -d 30s

# Use YAML config file
python -m apibench run --config examples/example_config.yaml

# Generate HTML report
python -m apibench run https://httpbin.org/get -C 10 -n 100 -f html -o report.html

# Generate report from existing JSON results
python -m apibench report result.json --format html --output report.html
```

---

## 📖 Detailed Usage Guide

### 🎯 CLI Arguments

```
usage: apibench run <url> [options]

Required:
  url                    Target API URL (optional with --config)

Concurrency:
  -C, --concurrency      Number of concurrent threads (default: 10)
  -n, --requests         Total number of requests
  -d, --duration         Test duration (e.g., 30s, 2m)
  --warmup               Number of warmup requests (default: 0)
  --ramp-up              Ramp-up duration (e.g., 10s)

Request Config:
  -m, --method           HTTP method (GET/POST/PUT/DELETE/PATCH, default: GET)
  -H, --header           Custom header (can be used multiple times)
  -b, --body             Request body content
  --timeout              Per-request timeout in seconds (default: 30)

Output:
  -f, --format           Report format: json / html / markdown / terminal (default: terminal)
  -o, --output           Output file path
  --config               YAML config file path
```

### 📝 YAML Configuration

```yaml
name: "API Performance Benchmark"

endpoints:
  - name: "Get Users"
    url: "https://jsonplaceholder.typicode.com/users"
    method: GET
    headers:
      Accept: "application/json"

  - name: "Create Post"
    url: "https://jsonplaceholder.typicode.com/posts"
    method: POST
    headers:
      Content-Type: "application/json"
    body: '{"title": "test", "body": "hello", "userId": 1}'

settings:
  concurrency: 10        # Concurrent threads
  requests: 100          # Total requests
  duration: 30s          # Duration (alternative to requests)
  timeout: 10s           # Request timeout
  warmup: 5              # Warmup requests
  ramp-up: 5s            # Ramp-up duration

output:
  format: [json, html, markdown]
  dir: "./results"
```

### 📊 Report Preview

**Terminal Output:**
```
╭─────────────────── APIBench Benchmark Results ───────────────────╮
│                                                                   │
│  Target:      https://httpbin.org/get                             │
│  Method:      GET                                                 │
│  Concurrency: 10                                                  │
│  Duration:    2.35s                                               │
│                                                                   │
│  ─── Request Statistics ───────────────────────────────────────── │
│  Total:       100                                                │
│  Success:     100  (100.0%)                                      │
│  Failed:      0    (0.0%)                                        │
│                                                                   │
│  ─── Response Time (ms) ──────────────────────────────────────── │
│  Min:         45.2                                               │
│  Mean:        78.5                                               │
│  Median:      72.3                                               │
│  P95:         132.7                                              │
│  P99:         189.4                                              │
│  Max:         234.1                                              │
│  Std Dev:     28.6                                               │
│                                                                   │
│  ─── Throughput ──────────────────────────────────────────────── │
│  RPS:         42.55 req/s                                        │
│                                                                   │
╰───────────────────────────────────────────────────────────────────╯
```

---

## 💡 Design Philosophy & Roadmap

### 🏗️ Design Principles

1. **Minimalism** — Zero core dependencies, works immediately after `pip install`
2. **Progressive Enhancement** — Standard library for basics, optional deps for advanced features
3. **Developer-Friendly** — Clear CLI output, detailed error messages, comprehensive docs & tests

### 🔧 Tech Stack

| Module | Choice | Reason |
|--------|--------|--------|
| HTTP Client | `urllib.request` | Built-in, zero dependencies |
| Concurrency | `concurrent.futures` | Built-in, clean API |
| CLI Framework | `argparse` | Built-in, feature-rich |
| Terminal UI | `rich` (optional) | Most active terminal library |
| Config Format | YAML | Human-readable, ideal for complex configs |

### 🗺️ Roadmap

- [ ] **v1.1** — WebSocket protocol support
- [ ] **v1.2** — Distributed testing mode (multi-node)
- [ ] **v1.3** — Historical result comparison & trend analysis
- [ ] **v2.0** — Web UI management interface
- [ ] **v2.1** — CI/CD integration plugins (GitHub Actions / GitLab CI)

---

## 📦 Build & Deployment

### 🔧 Local Development

```bash
# Install dev dependencies
pip install -e ".[full]"

# Run tests
python -m unittest discover tests/ -v

# Lint check
python -m flake8 apibench/
```

### 📦 Build PyPI Package

```bash
# Install build tools
pip install build

# Build sdist and wheel
python -m build

# Artifacts in dist/
ls dist/
```

### 🐳 Docker Deployment

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY . .
RUN pip install -e ".[full]"
ENTRYPOINT ["python", "-m", "apibench"]
```

```bash
docker build -t apibench .
docker run --rm apibench run https://httpbin.org/get -C 10 -n 100
```

### 🖥️ Compatibility

| Environment | Minimum | Recommended |
|-------------|---------|-------------|
| Python | 3.8 | 3.11+ |
| OS | Windows 10 / macOS 10.15 / Ubuntu 20.04 | Latest stable |
| Optional: rich | 13.0+ | Latest |
| Optional: pyyaml | 6.0+ | Latest |

---

## 🤝 Contributing

We welcome all forms of contributions!

### 📋 Commit Convention

Follow the **Angular Commit Convention**:

```
feat: new feature
fix: bug fix
docs: documentation update
refactor: code refactoring
test: test related
chore: build/tooling related
```

### 🔄 Workflow

1. **Fork** this repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit changes: `git commit -m "feat: add your feature"`
4. Push the branch: `git push origin feature/your-feature`
5. Submit a **Pull Request**

### 🐛 Issue Reporting

Please use [GitHub Issues](https://github.com/gitstq/APIBench/issues) to report bugs or suggest features. Include:

- Problem description / feature request details
- Steps to reproduce (for bugs)
- Environment info (Python version, OS)
- Expected vs actual behavior

---

## 📄 License

This project is licensed under the **MIT License**. See the [LICENSE](LICENSE) file for details.

> The MIT License permits free use, copying, modification, merging, publishing, distribution, sublicensing, and/or selling of this software, with the only requirement being the preservation of copyright and license notices.

---

<p align="center">
  Made with ❤️ by <a href="https://github.com/gitstq">gitstq</a>
</p>
