"""全局配置：环境变量优先，其次 settings.json（网页设置面板中保存），兼容 Windows / Linux。

LLM 配置生效优先级：
    环境变量（LLM_API_KEY / LLM_BASE_URL / LLM_MODEL）
    > backend/settings.json（网页「设置」面板中保存的配置）
    > 默认值
"""
import json
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent          # backend/
PROJECT_DIR = BASE_DIR.parent                        # 项目根目录
DATA_DIR = BASE_DIR / "data"
FRONTEND_DIR = PROJECT_DIR / "frontend"
INDEX_CACHE = BASE_DIR / "index_cache.pkl"
SETTINGS_FILE = BASE_DIR / "settings.json"           # GUI 中保存的配置（已加入 .gitignore）

LLM_TIMEOUT = float(os.environ.get("LLM_TIMEOUT", "30"))
RETRIEVE_TOP_K = int(os.environ.get("RETRIEVE_TOP_K", "4"))
DEFAULT_MODEL = os.environ.get("DEFAULT_MODEL", "deepseek-v4")


def _load_settings() -> dict:
    try:
        with open(SETTINGS_FILE, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}


def _save_settings(data: dict) -> None:
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def get_setting(key: str, default: str = "") -> str:
    value = _load_settings().get(key)
    return value if isinstance(value, str) else default


def update_settings(**kwargs) -> dict:
    """None 表示保持不变；空字符串表示清除；非空表示写入。"""
    data = _load_settings()
    for key, value in kwargs.items():
        if value is None:
            continue
        value = str(value).strip()
        if value:
            data[key] = value
        else:
            data.pop(key, None)
    _save_settings(data)
    return data


def llm_api_key() -> str:
    return os.environ.get("LLM_API_KEY", "") or get_setting("api_key")


def llm_base_url() -> str:
    return os.environ.get("LLM_BASE_URL", "") or get_setting("base_url")


def llm_model() -> str:
    return os.environ.get("LLM_MODEL", "") or get_setting("model") or DEFAULT_MODEL
