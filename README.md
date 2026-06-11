# CC-Switch-Nano

> 一款轻量的 Claude Code 模型厂商切换工具 —— 通过 Web 界面管理多个 AI 服务商配置，一键写入 `~/.claude/settings.json`。

## 预览

| 主页 | 添加厂商 |
|:---:|:---:|
| ![主页](./index_page.png) | ![添加厂商](./%E6%B7%BB%E5%8A%A0%E5%8E%82%E5%95%86.png) |

## 功能特性

- **多厂商管理**：在一个 Web 页面上统一管理多个 AI 服务商（DeepSeek、百度千帆、火山引擎、MiniMax、小米 等）的配置
- **一键切换**：把目标厂商的 7 个环境变量写入 `~/.claude/settings.json` 的 `env` 字段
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
git clone https://github.com/<your-username>/cc-switch-nano.git
cd cc-switch-nano

# 创建虚拟环境
python3 -m venv .venv
source .venv/bin/activate

# 安装依赖
pip install -r requirements.txt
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
```

默认监听 `http://0.0.0.0:8642`，浏览器访问 `http://127.0.0.1:8642` 即可。

> **安全提示**：默认绑定全部网卡（`0.0.0.0`）便于容器/Docker 使用，但意味着同一局域网内的其他设备可直接读取你的 API Token。建议本地使用时把 `main.py` 末行的 `host` 改为 `127.0.0.1`。

## 配置字段

`providers.json` 结构：

```json
{
  "providers": [
    {
      "name": "厂商显示名",
      "auth_token": "API Token",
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
| `auth_token` | `ANTHROPIC_AUTH_TOKEN` |
| `base_url` | `ANTHROPIC_BASE_URL` |
| `default_haiku_model` | `ANTHROPIC_DEFAULT_HAIKU_MODEL` |
| `default_opus_model` | `ANTHROPIC_DEFAULT_OPUS_MODEL` |
| `default_sonnet_model` | `ANTHROPIC_DEFAULT_SONNET_MODEL` |
| `model` | `ANTHROPIC_MODEL` |
| `subagent_model` | `CLAUDE_CODE_SUBAGENT_MODEL` |

## 项目结构

```
cc-switch-nano/
├── main.py                  # FastAPI 后端（路由、读写 providers.json / settings.json）
├── providers.json           # 本地厂商配置（含真实 Token，已 gitignore）
├── providers.example.json   # 配置模板（提交到仓库）
├── requirements.txt         # Python 依赖
├── templates/
│   └── index.html           # 单文件前端（原生 JS，无构建）
├── index_page.png           # 主页截图
├── 添加厂商.png              # 添加厂商弹窗截图
├── .gitignore
└── README.md
```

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

## 已知问题

- 切换时未填写的字段会写入空字符串（`""`），可能覆盖 `settings.json` 中已有的同名环境变量。计划改进为"只覆盖非空字段"。
- 并发切换存在竞态（多个标签页同时操作可能丢失更新）。计划加文件锁。
- 前端 inline `onclick` 直接拼接厂商名，理论上存在 JS 注入风险。计划改用 `data-*` 属性 + `addEventListener`。
- 监听 `0.0.0.0` 无访问控制，建议在公网/局域网环境加 basic auth 或改绑 `127.0.0.1`。

## 路线图

- [ ] 只写入非空字段（避免污染 settings.json）
- [ ] 修复前端 inline JS 注入
- [ ] 加文件锁处理并发
- [ ] 支持从 `settings.json` 删除冗余 env 键
- [ ] 增加基本访问控制（basic auth / 端口绑定开关）
- [ ] 单元测试

## 安全

- **`providers.json` 包含真实 API Token，已加入 `.gitignore` 永不提交到仓库**
- 切换/删除/更新等写操作直接修改 `~/.claude/settings.json`，请在执行前确认
- 公开分享截图或复现 bug 前，请先遮盖 Token

## License

MIT
