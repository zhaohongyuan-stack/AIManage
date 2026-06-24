"""
配置加载模块。

从 config/config.yaml 加载默认配置，按 APP_ENV 叠加 dev/prod 覆盖，
并支持环境变量覆盖（FR_API_BASE_URL、REDIS_URL、DEEPSEEK_API_KEY、ZHIPUAI_API_KEY 等）。
"""

from __future__ import annotations

import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, Field

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = PROJECT_ROOT / "config"

_ENV_PATTERN = re.compile(r"\$\{(\w+)\}")


class AppConfig(BaseModel):
    """应用基础配置。"""

    name: str = "agent-service"
    version: str = "0.1.0"
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False


class FrManageConfig(BaseModel):
    """FrManage HTTP 客户端配置。"""

    base_url: str = "http://localhost:8080/api/v1"
    timeout: int = 15
    retry_count: int = 1
    operator_user_id: int = 1


class McpConfig(BaseModel):
    """MCP 上下文持久化配置。"""

    storage: str = "redis"
    redis_url: str = "redis://localhost:6379/1"
    session_ttl: int = 3600


class ModelProfile(BaseModel):
    """单模型配置档。"""

    model: str
    max_tokens: int = 1024


class ModelConfig(BaseModel):
    """智谱 GLM 配置。"""

    provider: str = "zhipu"
    api_base: str = "https://open.bigmodel.cn/api/paas/v4"
    api_key: str = ""
    query: ModelProfile = Field(default_factory=lambda: ModelProfile(model="glm-4.5-air"))
    analysis: ModelProfile = Field(default_factory=lambda: ModelProfile(model="glm-4.7", max_tokens=4096))


class LimitsConfig(BaseModel):
    """查询硬限制。"""

    max_time_range_days: int = 365
    max_page_size: int = 100
    max_auto_pagination_pages: int = 10
    max_auto_pagination_rows: int = 1000
    max_detail_traversal: int = 50
    overflow_message: str = "数据量过大，请缩小查询范围"


class LoggingConfig(BaseModel):
    """日志配置。"""

    level: str = "INFO"
    json_format: bool = True


class MockConfig(BaseModel):
    """Mock 兜底配置。"""

    enabled: bool = False
    data_dir: str = "tests/mock_data"


class Settings(BaseModel):
    """应用全局配置。"""

    app: AppConfig = Field(default_factory=AppConfig)
    fr_manage: FrManageConfig = Field(default_factory=FrManageConfig)
    mcp: McpConfig = Field(default_factory=McpConfig)
    model: ModelConfig = Field(default_factory=ModelConfig)
    limits: LimitsConfig = Field(default_factory=LimitsConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    mock: MockConfig = Field(default_factory=MockConfig)
    env: str = "dev"


def _deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """
    深度合并两个字典，override 覆盖 base。
    """
    result = dict(base)
    for key, value in override.items():
        if key in result and isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = value
    return result


def _resolve_env_placeholders(value: Any) -> Any:
    """
    递归解析配置中的 ${ENV_VAR} 占位符。
    """
    if isinstance(value, str):

        def replacer(match: re.Match[str]) -> str:
            return os.getenv(match.group(1), "")

        return _ENV_PATTERN.sub(replacer, value)
    if isinstance(value, dict):
        return {k: _resolve_env_placeholders(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_resolve_env_placeholders(item) for item in value]
    return value


def _load_yaml(path: Path) -> dict[str, Any]:
    """加载 YAML 文件，不存在则返回空字典。"""
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data if isinstance(data, dict) else {}


def load_raw_config(env: str | None = None) -> dict[str, Any]:
    """
    加载合并后的原始配置字典。
    """
    app_env = env or os.getenv("APP_ENV", "dev")
    merged = _load_yaml(CONFIG_DIR / "config.yaml")
    merged = _deep_merge(merged, _load_yaml(CONFIG_DIR / f"config.{app_env}.yaml"))
    merged = _resolve_env_placeholders(merged)
    merged["env"] = app_env
    return merged


def apply_env_overrides(data: dict[str, Any]) -> dict[str, Any]:
    """
    环境变量覆盖关键连接项（优先级高于 YAML）。
    """
    fr = data.setdefault("fr_manage", {})
    mcp = data.setdefault("mcp", {})
    model = data.setdefault("model", {})

    if base_url := os.getenv("FR_API_BASE_URL"):
        fr["base_url"] = base_url
    if redis_url := os.getenv("REDIS_URL"):
        mcp["redis_url"] = redis_url
    if api_key := os.getenv("DEEPSEEK_API_KEY"):
        model["api_key"] = api_key
        model.setdefault("provider", "deepseek")
    if api_base := os.getenv("DEEPSEEK_API_BASE"):
        model["api_base"] = api_base
    if api_key := os.getenv("ZHIPUAI_API_KEY"):
        model["api_key"] = api_key
    if operator_id := os.getenv("FR_OPERATOR_USER_ID"):
        fr["operator_user_id"] = int(operator_id)

    return data


@lru_cache
def get_settings() -> Settings:
    """
    获取全局配置单例。
    """
    raw = apply_env_overrides(load_raw_config())
    return Settings.model_validate(raw)


def get_tools_config() -> dict[str, Any]:
    """
    加载工具注册表 config/tools.yaml。
    """
    return _load_yaml(CONFIG_DIR / "tools.yaml")
