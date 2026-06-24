"""
状态机执行引擎（Phase 2b）。

意图识别 → 生成任务清单 → 逐步执行 FT → 写入 MCP → 返回结果。
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from core.intent_mapping import get_intent_mapping
from core.intent_recognizer import IntentRecognizer, IntentResult
from core.response import AgentData, AgentResponse, TableData
from tools.ft.executor import execute_ft
from tools.ft.mcp_hook import append_ft_result_to_mcp

logger = logging.getLogger(__name__)


@dataclass
class TaskItem:
    """状态机任务项。"""

    task_id: str
    tool_id: str
    params: dict[str, Any] = field(default_factory=dict)
    status: str = "pending"


class StateMachineEngine:
    """
    根据意图生成任务清单并逐步执行 FT。
    Skill 多步编排待指导书后填充。
    """

    def __init__(self, recognizer: IntentRecognizer | None = None) -> None:
        self._recognizer = recognizer or IntentRecognizer()

    async def recognize_intent(self, user_input: str) -> IntentResult:
        """识别意图。"""
        return await self._recognizer.recognize(user_input)

    def build_task_list(self, intent: IntentResult) -> list[TaskItem]:
        """
        根据意图生成预设任务清单。

        @param intent 意图识别结果
        @returns 任务列表；Skill/unknown 返回空列表
        """
        if intent.intent == "unknown":
            return []

        cfg = get_intent_mapping().get(intent.intent, {})
        intent_type = cfg.get("type")

        if intent_type == "skill":
            return []

        if intent_type != "ft":
            return []

        tool_id = cfg.get("tool_id")
        if not tool_id:
            return []

        allowed = set(cfg.get("params") or [])
        params = {k: v for k, v in intent.entities.items() if k in allowed or not allowed}
        if "pageNum" in allowed and "pageNum" not in params:
            params.setdefault("pageNum", 1)
        if "pageSize" in allowed and "pageSize" not in params:
            params.setdefault("pageSize", 10)

        return [
            TaskItem(
                task_id="T1",
                tool_id=tool_id,
                params=params,
                status="pending",
            )
        ]

    def _skill_placeholder_message(self, intent: IntentResult) -> str:
        """Skill 占位提示文案。"""
        cfg = get_intent_mapping().get(intent.intent, {})
        name = cfg.get("description") or intent.intent
        return f"「{name}」属于 Skill 分析类能力，业务口径待指导书，请暂用 FT 接口查询基础数据"

    async def run(
        self,
        user_input: str,
        session_id: str | None = None,
        *,
        mcp=None,
        trace_id: str | None = None,
    ) -> AgentResponse:
        """
        执行完整状态机链路。

        @param user_input 用户自然语言
        @param session_id MCP 会话 ID（可选，有则写入执行步骤）
        @param mcp MCPContextManager 实例
        @param trace_id 请求追踪 ID
        """
        intent = await self.recognize_intent(user_input)

        if intent.intent == "unknown":
            return AgentResponse(
                code=40001,
                msg="未能识别查询意图，请换一种说法或直接使用 /api/tools/{ft_id}",
                data=AgentData(raw={"session_id": session_id}) if session_id else None,
            )

        cfg = get_intent_mapping().get(intent.intent, {})
        if cfg.get("type") == "skill":
            return AgentResponse(
                code=501,
                msg=self._skill_placeholder_message(intent),
                data=AgentData(raw={"session_id": session_id, "intent": intent.intent})
                if session_id
                else None,
            )

        tasks = self.build_task_list(intent)
        if not tasks:
            return AgentResponse.failure(msg="无法生成任务清单", code=50001)

        last_response: AgentResponse | None = None
        executed: list[dict[str, Any]] = []

        for task in tasks:
            result = await execute_ft(task.tool_id, task.params, trace_id=trace_id)
            task.status = "done" if result.code == 0 else "failed"
            executed.append(
                {
                    "task_id": task.task_id,
                    "tool_id": task.tool_id,
                    "params": task.params,
                    "status": task.status,
                }
            )

            if mcp is not None and session_id:
                await append_ft_result_to_mcp(mcp, session_id, task.tool_id, result)

            if result.code != 0:
                raw = {"intent": intent.intent, "confidence": intent.confidence, "tasks": executed}
                if session_id:
                    raw["session_id"] = session_id
                return AgentResponse(
                    code=result.code,
                    msg=result.msg,
                    data=AgentData(summary=result.msg or "", raw=raw),
                )

            last_response = result

        if last_response is None or last_response.data is None:
            return AgentResponse.failure(msg="执行完成但无结果", code=50002)

        data = last_response.data
        raw_out: dict[str, Any] = {
            "intent": intent.intent,
            "confidence": intent.confidence,
            "tasks": executed,
            "user_input": user_input,
        }
        if session_id:
            raw_out["session_id"] = session_id
        if isinstance(data.raw, dict):
            raw_out["ft_raw"] = data.raw
        elif data.raw is not None:
            raw_out["ft_raw"] = data.raw

        return AgentResponse.success(
            summary=data.summary,
            table=data.table if isinstance(data.table, TableData) else TableData(),
            raw=raw_out,
        )
