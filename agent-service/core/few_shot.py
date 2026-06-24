"""
Few-shot 示例加载与 Prompt 格式化。

从 mcp/few_shot.yaml 读取正反案例，供意图识别器拼入系统提示词。
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

MCP_DIR = Path(__file__).resolve().parent.parent / "mcp"
FEW_SHOT_PATH = MCP_DIR / "few_shot.yaml"


@lru_cache
def load_few_shot_config() -> dict[str, Any]:
    """
    加载 few_shot.yaml（进程内缓存）。

    @returns 原始 YAML 字典，文件不存在时返回空 dict
    """
    if not FEW_SHOT_PATH.exists():
        return {}
    with FEW_SHOT_PATH.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}
    return data if isinstance(data, dict) else {}


def format_few_shot_prompt_section(config: dict[str, Any] | None = None) -> str:
    """
    将 few_shot.yaml 格式化为可嵌入系统 Prompt 的文本块。

    @param config 可选已加载配置，默认从文件读取
    @returns 格式化后的 Few-shot 段落，无案例时返回空字符串
    """
    data = config if config is not None else load_few_shot_config()
    groups = data.get("examples") or []
    if not groups:
        return ""

    sections: list[str] = ["Few-shot 参考示例（请模仿正例格式，避开反例错误）："]

    for group in groups:
        if not isinstance(group, dict):
            continue
        group_type = group.get("type", "")
        description = group.get("description", "")
        cases = group.get("cases") or []
        if not cases:
            continue

        sections.append(f"\n## {description}")

        if group_type == "intent_positive":
            for case in cases:
                if not isinstance(case, dict):
                    continue
                user = case.get("user", "")
                correct = case.get("correct", {})
                sections.append(
                    f'- 用户：「{user}」\n  输出：{json.dumps(correct, ensure_ascii=False)}'
                )
        elif group_type == "intent_negative":
            for case in cases:
                if not isinstance(case, dict):
                    continue
                user = case.get("user", "")
                wrong = case.get("wrong", "")
                correct = case.get("correct", "")
                reason = case.get("reason", "")
                sections.append(
                    f'- 用户：「{user}」\n'
                    f"  错误：{wrong} → 正确：{correct}\n"
                    f"  原因：{reason}"
                )
        elif group_type == "output_format":
            for case in cases:
                if not isinstance(case, dict):
                    continue
                scenario = case.get("scenario", "")
                output = case.get("output", {})
                sections.append(
                    f"- 场景：{scenario}\n"
                    f"  输出：{json.dumps(output, ensure_ascii=False)}"
                )
        else:
            for case in cases:
                if isinstance(case, dict):
                    sections.append(f"- {json.dumps(case, ensure_ascii=False)}")

    return "\n".join(sections)
