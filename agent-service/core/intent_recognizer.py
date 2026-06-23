"""
意图识别器（Phase 2 实现）。

当前为骨架：返回未识别占位，避免猜测业务意图。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class IntentResult:
    """意图识别结果。"""

    intent: str
    confidence: float = 0.0
    entities: dict[str, Any] = field(default_factory=dict)


class IntentRecognizer:
    """
    将用户自然语言映射为 intent + entities。
    Phase 2 接入 GLM 后实现；Phase 1 仅提供占位。
    """

    def recognize(self, user_input: str) -> IntentResult:
        """
        识别用户意图。

        @param user_input 用户输入文本
        @returns 意图识别结果
        """
        _ = user_input
        return IntentResult(intent="unknown", confidence=0.0, entities={})
