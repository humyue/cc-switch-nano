"""
SwitchCC - Claude Code 模型厂商切换工具

FastAPI 后端应用，提供模型厂商配置的 CRUD 接口和切换功能。
"""

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

app = FastAPI(title="SwitchCC", description="Claude Code 模型厂商切换工具")

# 路径配置
BASE_DIR = Path(__file__).parent
PROVIDERS_FILE = BASE_DIR / "providers.json"
SETTINGS_FILE = Path.home() / ".claude" / "settings.json"


class Provider(BaseModel):
    """模型厂商配置模型"""
    name: str
    # 认证方式二选一：auth_token -> ANTHROPIC_AUTH_TOKEN，api_key -> ANTHROPIC_API_KEY
    auth_type: str = "auth_token"
    auth_token: str = ""
    base_url: str = ""
    default_haiku_model: str = ""
    default_opus_model: str = ""
    default_sonnet_model: str = ""
    model: str = ""
    subagent_model: str = ""


class SwitchRequest(BaseModel):
    """切换厂商请求模型"""
    name: str


def load_providers() -> dict:
    """加载厂商配置文件

    Returns:
        dict: 包含 providers 列表和 active 名称的字典
    """
    if not PROVIDERS_FILE.exists():
        return {"providers": [], "active": ""}
    with open(PROVIDERS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_providers(data: dict) -> None:
    """保存厂商配置到文件

    Args:
        data: 包含 providers 列表和 active 名称的字典
    """
    with open(PROVIDERS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def load_settings() -> dict:
    """加载 Claude Code settings.json

    Returns:
        dict: settings.json 的完整内容
    """
    if not SETTINGS_FILE.exists():
        raise HTTPException(status_code=404, detail="settings.json 不存在")
    with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_settings(data: dict) -> None:
    """保存 Claude Code settings.json

    Args:
        data: settings.json 的完整内容
    """
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def provider_to_env(provider: Provider) -> dict:
    """将厂商配置转换为 settings.json 的 env 字段

    Args:
        provider: 厂商配置对象

    Returns:
        dict: 环境变量字典
    """
    env = {
        "ANTHROPIC_BASE_URL": provider.base_url,
        "ANTHROPIC_DEFAULT_HAIKU_MODEL": provider.default_haiku_model,
        "ANTHROPIC_DEFAULT_OPUS_MODEL": provider.default_opus_model,
        "ANTHROPIC_DEFAULT_SONNET_MODEL": provider.default_sonnet_model,
        "ANTHROPIC_MODEL": provider.model,
        "CLAUDE_CODE_SUBAGENT_MODEL": provider.subagent_model,
    }
    # 认证字段二选一：按 auth_type 写入对应环境变量
    if provider.auth_type == "api_key":
        env["ANTHROPIC_API_KEY"] = provider.auth_token
    else:
        env["ANTHROPIC_AUTH_TOKEN"] = provider.auth_token
    return env


def apply_to_settings(provider: Provider) -> None:
    """将厂商配置写入 settings.json 的 env 字段

    只覆盖非空字段；认证字段按 auth_type 互斥写入，清除未选中的那个，
    避免 ANTHROPIC_AUTH_TOKEN 与 ANTHROPIC_API_KEY 同时残留。

    Args:
        provider: 厂商配置对象
    """
    settings = load_settings()
    if "env" not in settings:
        settings["env"] = {}
    env_updates = provider_to_env(provider)
    # 只覆盖非空字段，避免用户已有的非空环境变量被空字符串清空
    non_empty_updates = {k: v for k, v in env_updates.items() if v}
    settings["env"].update(non_empty_updates)
    # 认证字段互斥：清除未选中的那个，避免残留导致 Claude Code 误用
    if provider.auth_type == "api_key":
        settings["env"].pop("ANTHROPIC_AUTH_TOKEN", None)
    else:
        settings["env"].pop("ANTHROPIC_API_KEY", None)
    save_settings(settings)


def env_to_provider(name: str, env: dict) -> Provider:
    """从 settings.json 的 env 字段提取厂商配置

    Args:
        name: 厂商名称
        env: 环境变量字典

    Returns:
        Provider: 厂商配置对象
    """
    # 优先识别 ANTHROPIC_API_KEY，其次 ANTHROPIC_AUTH_TOKEN
    auth_token = env.get("ANTHROPIC_AUTH_TOKEN", "")
    api_key = env.get("ANTHROPIC_API_KEY", "")
    if api_key and not auth_token:
        auth_type = "api_key"
        auth_value = api_key
    else:
        auth_type = "auth_token"
        auth_value = auth_token
    return Provider(
        name=name,
        auth_type=auth_type,
        auth_token=auth_value,
        base_url=env.get("ANTHROPIC_BASE_URL", ""),
        default_haiku_model=env.get("ANTHROPIC_DEFAULT_HAIKU_MODEL", ""),
        default_opus_model=env.get("ANTHROPIC_DEFAULT_OPUS_MODEL", ""),
        default_sonnet_model=env.get("ANTHROPIC_DEFAULT_SONNET_MODEL", ""),
        model=env.get("ANTHROPIC_MODEL", ""),
        subagent_model=env.get("CLAUDE_CODE_SUBAGENT_MODEL", ""),
    )


# 模板
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


@app.get("/", response_class=HTMLResponse)
async def index(request: Request):
    """渲染前端页面

    Args:
        request: FastAPI 请求对象

    Returns:
        HTMLResponse: 渲染后的 HTML 页面
    """
    return templates.TemplateResponse(request, "index.html")


@app.get("/api/providers")
async def get_providers():
    """获取所有厂商配置及当前激活状态

    Returns:
        dict: 包含 providers 列表和 active 名称
    """
    return load_providers()


@app.post("/api/providers")
async def add_provider(provider: Provider):
    """添加新的厂商配置

    Args:
        provider: 厂商配置对象

    Returns:
        dict: 操作结果
    """
    data = load_providers()
    for p in data["providers"]:
        if p["name"] == provider.name:
            raise HTTPException(status_code=400, detail=f"厂商 '{provider.name}' 已存在")
    data["providers"].append(provider.model_dump())
    save_providers(data)
    return {"message": "添加成功", "provider": provider.model_dump()}


@app.put("/api/providers/{name}")
async def update_provider(name: str, provider: Provider):
    """更新厂商配置

    Args:
        name: 厂商名称
        provider: 新的厂商配置对象

    Returns:
        dict: 操作结果
    """
    data = load_providers()
    for i, p in enumerate(data["providers"]):
        if p["name"] == name:
            was_active = data["active"] == name
            data["providers"][i] = provider.model_dump()
            if was_active:
                # 改名时 active 跟随到新名
                data["active"] = provider.name
            save_providers(data)
            if was_active:
                # 编辑的是当前激活厂商：立即同步到 settings.json，使其马上生效
                apply_to_settings(provider)
                return {"message": f"更新成功，已同步到 {provider.name}", "provider": provider.model_dump()}
            return {"message": "更新成功", "provider": provider.model_dump()}
    raise HTTPException(status_code=404, detail=f"厂商 '{name}' 不存在")


@app.delete("/api/providers/{name}")
async def delete_provider(name: str):
    """删除厂商配置

    Args:
        name: 厂商名称

    Returns:
        dict: 操作结果
    """
    data = load_providers()
    original_len = len(data["providers"])
    data["providers"] = [p for p in data["providers"] if p["name"] != name]
    if len(data["providers"]) == original_len:
        raise HTTPException(status_code=404, detail=f"厂商 '{name}' 不存在")
    if data["active"] == name:
        data["active"] = ""
    save_providers(data)
    return {"message": "删除成功"}


@app.post("/api/switch")
async def switch_provider(req: SwitchRequest):
    """切换到指定厂商，将配置写入 settings.json

    Args:
        req: 切换请求，包含目标厂商名称

    Returns:
        dict: 操作结果
    """
    data = load_providers()
    target = None
    for p in data["providers"]:
        if p["name"] == req.name:
            target = p
            break
    if not target:
        raise HTTPException(status_code=404, detail=f"厂商 '{req.name}' 不存在")

    provider = Provider(**target)
    apply_to_settings(provider)

    data["active"] = req.name
    save_providers(data)

    return {"message": f"已切换到 {req.name}", "active": req.name}


@app.get("/api/current")
async def get_current():
    """获取当前激活的厂商配置

    Returns:
        dict: 当前激活的厂商信息，包含从 settings.json 实时读取的配置
    """
    data = load_providers()
    active = data.get("active", "")
    if not active:
        return {"active": "", "provider": None}

    for p in data["providers"]:
        if p["name"] == active:
            return {"active": active, "provider": p}

    return {"active": "", "provider": None}


@app.post("/api/import-current")
async def import_current():
    """从当前 settings.json 导入配置为新厂商

    Returns:
        dict: 操作结果
    """
    settings = load_settings()
    env = settings.get("env", {})
    data = load_providers()

    # 用 base_url 推断厂商名称，重名时自动加 -2/-3 后缀
    base_url = env.get("ANTHROPIC_BASE_URL", "")
    base_name = _infer_provider_name(base_url)
    existing_names = {p["name"] for p in data["providers"]}
    name = _dedupe_name(base_name, existing_names)

    provider = env_to_provider(name, env)
    data["providers"].append(provider.model_dump())
    data["active"] = name
    save_providers(data)

    return {"message": f"已导入当前配置为 '{name}'", "provider": provider.model_dump()}


def _dedupe_name(base: str, existing: set) -> str:
    """名称去重，冲突时追加 -2/-3 后缀

    Args:
        base: 原始名称
        existing: 已存在的名称集合

    Returns:
        str: 不冲突的名称
    """
    if base not in existing:
        return base
    n = 2
    while f"{base}-{n}" in existing:
        n += 1
    return f"{base}-{n}"


def _infer_provider_name(base_url: str) -> str:
    """从 base_url 推断厂商名称

    Args:
        base_url: API 基础 URL

    Returns:
        str: 推断的厂商名称
    """
    url_lower = base_url.lower()
    if "deepseek" in url_lower:
        return "DeepSeek"
    if "qianfan" in url_lower or "baidubce" in url_lower:
        return "百度千帆"
    if "openrouter" in url_lower:
        return "OpenRouter"
    if "silicon" in url_lower:
        return "硅基流动"
    if "zhipu" in url_lower or "bigmodel" in url_lower:
        return "智谱AI"
    if "moonshot" in url_lower or "kimi" in url_lower:
        return "Moonshot"
    if "anthropic" in url_lower:
        return "Anthropic"
    if "openai" in url_lower:
        return "OpenAI"
    if "volces" in url_lower:
        return "火山引擎"
    if "xiaomi" in url_lower:
        return "小米"
    if "minimaxi" in url_lower:
        return "Minimax"
    
    return "自定义"


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8642)
