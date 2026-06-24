"""
意图识别器（Phase 2b：DeepSeek-V4-Flash）。

将用户自然语言映射为 intent + entities，供状态机生成任务清单。
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any

from clients.llm_client import LLMClient
from core.intent_mapping import get_intent_mapping, list_ft_intents

logger = logging.getLogger(__name__)

_INTENT_SYSTEM_PROMPT = """你是酒店进销存系统的意图识别助手。根据用户问题，从下列 FT 意图中选择一个最匹配的 intent，并提取调用参数。

可用 FT 意图（JSON 数组）：
{ft_intents}

规则：
1. 只能从上述 intent 名称中选择，或返回 intent 为 "unknown"
2. 明细类问题（如「采购单123明细」「入库单详情」）选对应的 *_detail_query 意图
3. 分析/排行/对比/汇总类复杂问题若不在列表中，返回 "unknown"
4. params 只包含上述意图允许的参数字段；分页默认 pageNum=1, pageSize=10
5. 不要编造 ID；用户未提供 purchaseId/inboundId/receiveId 时不要填这些字段

严格只输出 JSON，格式：
{{"intent": "意图名", "confidence": 0.0到1.0, "params": {{}}}}
"""


@dataclass
class IntentResult:
    """意图识别结果。"""

    intent: str
    confidence: float = 0.0
    entities: dict[str, Any] = field(default_factory=dict)


class IntentRecognizer:
    """
    使用 DeepSeek 将用户自然语言映射为 intent + params。
    """

    def __init__(self, llm: LLMClient | None = None) -> None:
        self._llm = llm or LLMClient()

    def _build_system_prompt(self) -> str:
        """构建含 FT 清单的系统提示词。"""
        ft_list = json.dumps(list_ft_intents(), ensure_ascii=False, indent=2)
        return _INTENT_SYSTEM_PROMPT.format(ft_intents=ft_list)

    async def recognize(self, user_input: str) -> IntentResult:
        """
        识别用户意图。

        @param user_input 用户输入文本
        @returns 意图识别结果
        """
        text = (user_input or "").strip()
        if not text:
            return IntentResult(intent="unknown", confidence=0.0)

        try:
            content = await self._llm.chat_completion(
                [
                    {"role": "system", "content": self._build_system_prompt()},
                    {"role": "user", "content": text},
                ],
            )
            parsed = LLMClient.parse_json_content(content)
        except Exception:
            logger.exception("意图识别失败 user_input=%s", text[:100])
            return IntentResult(intent="unknown", confidence=0.0)

        intent = str(parsed.get("intent", "unknown"))
        mapping = get_intent_mapping()
        if intent not in mapping:
            intent = "unknown"

        confidence = float(parsed.get("confidence", 0.0))
        params = parsed.get("params") or {}
        if not isinstance(params, dict):
            params = {}

        return IntentResult(intent=intent, confidence=confidence, entities=params)
