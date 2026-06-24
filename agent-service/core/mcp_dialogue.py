"""
MCP 对话历史格式化与轮次摘要。

供意图识别 Prompt 增量拼接，避免每轮全量重传 Few-shot。
"""

from __future__ import annotations

from typing import Any

from core.response import AgentResponse

MAX_HISTORY_TURNS = 5


def format_dialogue_history(
    dialogue: list[dict[str, Any]] | None,
    *,
    limit: int = MAX_HISTORY_TURNS,
) -> str:
    """
    将 MCP 对话历史格式化为 Prompt 段落。

    @param dialogue 会话 dialogue 列表
    @param limit 最多包含最近几轮
    @returns 空字符串或格式化历史块
    """
    if not dialogue:
        return ""

    recent = dialogue[-limit:]
    lines = ["对话历史摘要（最近几轮，供理解追问语境）："]
    for idx, turn in enumerate(recent, start=1):
        if not isinstance(turn, dict):
            continue
        user = turn.get("user", "")
        intent = turn.get("intent", "")
        summary = turn.get("summary", "")
        status = "成功" if turn.get("ok", True) else "失败"
        lines.append(f'{idx}. 用户：「{user}」→ intent={intent} → {summary}（{status}）')

    return "\n".join(lines)


def build_turn_summary(
    response: AgentResponse,
    intent: Any | None = None,
) -> str:
    """
    从本轮响应提取简短摘要（非全量 table/raw）。

    @param response Chat/FT/Skill 最终响应
    @param intent 可选意图结果对象（需有 intent 属性）
    @returns 单行摘要，最长 200 字符
    """
    parts: list[str] = []

    intent_name = getattr(intent, "intent", None) if intent is not None else None
    if intent_name and intent_name != "unknown":
        parts.append(f"intent={intent_name}")

    if response.data and getattr(response.data, "summary", None):
        parts.append(response.data.summary)
    elif response.msg:
        parts.append(response.msg)

    text = "；".join(p for p in parts if p) or "无摘要"
    return text[:200]
