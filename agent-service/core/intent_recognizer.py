"""
意图识别器（Phase 2b：DeepSeek-V4-Flash）。

将用户自然语言映射为 intent + entities，供状态机生成任务清单。
支持 MCP 会话：首轮全量 Few-shot，后续仅追加对话历史摘要。
"""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from typing import Any

from clients.llm_client import LLMClient
from core.few_shot import format_few_shot_prompt_section
from core.intent_mapping import get_intent_mapping, list_ft_intents, list_skill_intents
from core.mcp_dialogue import format_dialogue_history

logger = logging.getLogger(__name__)

_INTENT_SYSTEM_PROMPT = """你是酒店进销存系统的意图识别助手。根据用户问题，从下列意图中选择一个最匹配的 intent，并提取调用参数。

可用 FT 意图（JSON 数组）：
{ft_intents}

可用 Skill 分析意图（JSON 数组，复杂分析/排行/对比/汇总优先选 Skill）：
{skill_intents}

{history_section}

{few_shot_section}

规则：
1. 只能从上述 intent 名称中选择，或返回 intent 为 "unknown"
2. 明细类问题（如「采购单123明细」）选对应的 FT *_detail_query 意图
3. 「库存健康/预警分析」→ inventory_health_query；「部门消耗排行」→ dept_consumption_query；
   「供应商对比」→ supplier_compare_query；「月度/半年出入库汇总」→ monthly_summary_query
4. params 只包含该意图允许的参数字段；分页默认 pageNum=1, pageSize=10
5. Skill 可选参数：topN、deptIds（部门ID数组，限制分析范围）、startTime/endTime、days、includeCategoryDetail
6. 不要编造 ID；用户未提供 purchaseId/inboundId/receiveId 时不要填这些字段
7. 若存在对话历史，追问应结合上一轮 intent 与结果摘要理解（如「那采购呢」需联系上文）

严格只输出 JSON，格式：
{{"intent": "意图名", "confidence": 0.0到1.0, "params": {{}}}}
"""

_FEW_SHOT_ALREADY_LOADED_NOTE = (
    "（本会话 Few-shot 已在首轮注入 MCP，本次不再重复传输案例；请结合上方对话历史理解追问。）"
)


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

    def _build_system_prompt(
        self,
        *,
        include_few_shot: bool = True,
        history_section: str = "",
    ) -> str:
        """
        构建系统提示词，Few-shot 与对话历史分块拼接。

        @param include_few_shot 是否包含完整 Few-shot（首轮为 True）
        @param history_section MCP 对话历史摘要段落
        """
        ft_list = json.dumps(list_ft_intents(), ensure_ascii=False, indent=2)
        skill_list = json.dumps(list_skill_intents(), ensure_ascii=False, indent=2)

        if include_few_shot:
            few_shot_section = format_few_shot_prompt_section()
        else:
            few_shot_section = _FEW_SHOT_ALREADY_LOADED_NOTE

        history_block = history_section.strip()
        if history_block:
            history_block = history_block + "\n"

        return _INTENT_SYSTEM_PROMPT.format(
            ft_intents=ft_list,
            skill_intents=skill_list,
            history_section=history_block,
            few_shot_section=few_shot_section,
        )

    async def recognize(
        self,
        user_input: str,
        *,
        session_id: str | None = None,
        mcp=None,
    ) -> IntentResult:
        """
        识别用户意图。

        @param user_input 用户输入文本
        @param session_id MCP 会话 ID（有则读历史、按需省略 Few-shot）
        @param mcp MCPContextManager 实例
        @returns 意图识别结果
        """
        text = (user_input or "").strip()
        if not text:
            return IntentResult(intent="unknown", confidence=0.0)

        include_few_shot = True
        history_section = ""

        if mcp is not None and session_id and await mcp.session_exists(session_id):
            include_few_shot = not await mcp.is_few_shot_loaded(session_id)
            dialogue = await mcp.get_dialogue_history(session_id)
            history_section = format_dialogue_history(dialogue)

        try:
            content = await self._llm.chat_completion(
                [
                    {
                        "role": "system",
                        "content": self._build_system_prompt(
                            include_few_shot=include_few_shot,
                            history_section=history_section,
                        ),
                    },
                    {"role": "user", "content": text},
                ],
            )
            parsed = LLMClient.parse_json_content(content)
        except Exception:
            logger.exception("意图识别失败 user_input=%s", text[:100])
            return IntentResult(intent="unknown", confidence=0.0)

        if mcp is not None and session_id and include_few_shot:
            await mcp.mark_few_shot_loaded(session_id)

        intent = str(parsed.get("intent", "unknown"))
        mapping = get_intent_mapping()
        if intent not in mapping:
            intent = "unknown"

        confidence = float(parsed.get("confidence", 0.0))
        params = parsed.get("params") or {}
        if not isinstance(params, dict):
            params = {}

        return IntentResult(intent=intent, confidence=confidence, entities=params)
