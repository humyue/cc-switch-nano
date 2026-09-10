# CC-Switch-Nano

> 一款轻量的 Claude Code 模型厂商切换工具 —— 通过 Web 界面管理多个 AI 服务商配置，一键写入 `~/.claude/settings.json`。

## 预览

| 主页 | 添加厂商 |
|:---:|:---:|
| ![主页](./assets/index_page.png) | ![添加厂商](./assets/%E6%B7%BB%E5%8A%A0%E5%8E%82%E5%95%86.png) |

## 功能特性

- **多厂商管理**：在一个 Web 页面上统一管理多个 AI 服务商（DeepSeek、百度千帆、火山引擎、MiniMax、小米 等）的配置
- **一键切换**：把目标厂商的 7 个环境变量写入 `~/.claude/settings.json` 的 `env` 字段，编辑当前激活厂商时自动同步生效
- **认证方式二选一**：支持 `ANTHROPIC_AUTH_TOKEN` 与 `ANTHROPIC_API_KEY` 两种鉴权变量，写入时自动清除另一个
- **从当前配置导入**：读取 `settings.json` 中已存在的环境变量，按 `base_url` 推断厂商名并入库
- **纯本地运行**：FastAPI 单文件后端 + 单文件前端，无外部依赖、无数据库
- **极简部署**：一个 Python 进程，浏览器打开即用

## 快速开始

### 环境要求

- Python 3.10+
- 已安装 Claude Code（`~/.claude/settings.json` 应存在）

### 安装

```bash
# 克隆仓库
git clone https://github.com/humyue/cc-switch-nano.git
cd cc-switch-nano

# 创建虚拟环境
python3 -m venv .venv
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt



## 推荐（速度更快）

# 使用uv创建虚拟环境
uv venv --python 3.10 --seed
source .venv/bin/activate

# 安装依赖
uv pip install -r requirements.txt
```

### 配置

复制示例文件得到本地配置：

```bash
cp providers.example.json providers.json
```

然后用编辑器打开 `providers.json`，按下面的字段格式填入你自己的厂商信息（详见后文"配置字段"）。

### 启动

```bash
python main.py
或
uvicorn main:app  --host 127.0.0.1 --port 8642 --reload

# 后台运行
nohup uvicorn main:app  --host 127.0.0.1 --port 8642 --reload > cc.log 2>&1 &
```

默认监听 `http://127.0.0.1:8642`，浏览器访问 `http://127.0.0.1:8642` 即可。


## 配置字段

`providers.json` 结构：

```json
{
  "providers": [
    {
      "name": "厂商显示名",
      "auth_type": "auth_token",
      "auth_token": "API Token / API Key",
      "base_url": "https://api.example.com/anthropic",
      "default_haiku_model": "haiku 模型名",
      "default_opus_model": "opus 模型名",
      "default_sonnet_model": "sonnet 模型名",
      "model": "默认模型 (ANTHROPIC_MODEL)",
      "subagent_model": "子代理模型 (CLAUDE_CODE_SUBAGENT_MODEL)"
    }
  ],
  "active": "当前激活的厂商名"
```

字段名与 Claude Code 识别的环境变量一一对应（见下表），切换时会把这些字段写入 `settings.json` 的 `env` 子对象。

| 字段 | 对应环境变量 |
|---|---|
| `auth_type` | 认证方式开关，决定下方 `auth_token` 写入哪个变量（`auth_token` / `api_key`） |
| `auth_token` | `auth_type` 为 `auth_token`（默认）时 → `ANTHROPIC_AUTH_TOKEN`；为 `api_key` 时 → `ANTHROPIC_API_KEY` |
| `base_url` | `ANTHROPIC_BASE_URL` |
| `default_haiku_model` | `ANTHROPIC_DEFAULT_HAIKU_MODEL` |
| `default_opus_model` | `ANTHROPIC_DEFAULT_OPUS_MODEL` |
| `default_sonnet_model` | `ANTHROPIC_DEFAULT_SONNET_MODEL` |
| `model` | `ANTHROPIC_MODEL` |
| `subagent_model` | `CLAUDE_CODE_SUBAGENT_MODEL` |

### 认证方式二选一

不同服务商对认证变量的要求不同，因此提供 `auth_type` 开关，**同一时刻只会写入其中一个变量**，另一个会被自动清除，避免两者同时存在导致 Claude Code 鉴权混淆：

| `auth_type` | 写入的环境变量 | 适用情形 |
|---|---|---|
| `auth_token`（默认） | `ANTHROPIC_AUTH_TOKEN` | 大多数中转 / 官方兼容端点 |
| `api_key` | `ANTHROPIC_API_KEY` | 部分订阅或服务商要求使用 API Key |

- 省略 `auth_type` 字段时按 `auth_token` 处理，**旧配置文件可直接沿用**。
- 用界面添加 / 编辑时，在「认证方式」下拉框中选择即可，字段说明会自动切换。
- 从 `settings.json` 导入时会自动识别当前生效的是哪一个，因此导入后能保留原有认证方式。


## API 接口

| 方法 | 路径 | 说明 |
|---|---|---|
| GET | `/` | 渲染前端页面 |
| GET | `/api/providers` | 列出所有厂商及当前激活项 |
| POST | `/api/providers` | 新增厂商 |
| PUT | `/api/providers/{name}` | 更新厂商（按 name 定位） |
| DELETE | `/api/providers/{name}` | 删除厂商 |
| POST | `/api/switch` | 切换到指定厂商（写入 settings.json） |
| GET | `/api/current` | 获取当前激活的厂商 |
| POST | `/api/import-current` | 从 settings.json 导入当前配置为新厂商 |


## License

MIT
