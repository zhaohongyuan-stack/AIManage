"""
意图映射配置加载。

从 config/intents.yaml 读取 intent → FT/Skill 映射，供状态机生成任务清单。
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

CONFIG_DIR = Path(__file__).resolve().parent.parent / "config"


@lru_cache
def get_intent_mapping() -> dict[str, dict[str, Any]]:
    """
    加载意图映射表。

    @returns intent 名称 → 配置字典
    """
    path = CONFIG_DIR / "intents.yaml"
    if not path.exists():
        return {}
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data.get("intents", {})


def list_ft_intents() -> list[dict[str, Any]]:
    """
    返回所有 FT 类意图（供 LLM prompt 使用）。

    @returns 意图描述列表
    """
    mapping = get_intent_mapping()
    result = []
    for name, cfg in mapping.items():
        if cfg.get("type") == "ft":
            result.append(
                {
                    "intent": name,
                    "description": cfg.get("description", ""),
                    "params": cfg.get("params", []),
                }
            )
    return result


def list_skill_intents() -> list[dict[str, Any]]:
    """
    返回所有 Skill 类意图（供 LLM prompt 使用）。

    @returns 意图描述列表
    """
    mapping = get_intent_mapping()
    result = []
    for name, cfg in mapping.items():
        if cfg.get("type") == "skill":
            result.append(
                {
                    "intent": name,
                    "description": cfg.get("description", ""),
                    "params": cfg.get("params", []),
                }
            )
    return result
