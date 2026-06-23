"""
状态机执行引擎（Phase 2 实现）。

当前为骨架：预留任务清单编排入口，不执行 Skill 业务逻辑。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from core.intent_recognizer import IntentRecognizer, IntentResult
from core.response import AgentResponse


@dataclass
class TaskItem:
    """状态机任务项。"""

    task_id: str
    tool_id: str
    params: dict[str, Any] = field(default_factory=dict)
    status: str = "pending"


class StateMachineEngine:
    """
    根据意图生成任务清单并逐步执行。
    Phase 1 仅暴露接口；FT 直连由路由层处理。
    """

    def __init__(self) -> None:
        self._recognizer = IntentRecognizer()

    def recognize_intent(self, user_input: str) -> IntentResult:
        """识别意图。"""
        return self._recognizer.recognize(user_input)

    def build_task_list(self, intent: IntentResult) -> list[TaskItem]:
        """
        根据意图生成预设任务清单。
        Skill 相关业务任务待指导书后填充。
        """
        if intent.intent == "unknown":
            return []
        return [
            TaskItem(
                task_id="T1",
                tool_id="placeholder",
                params=intent.entities,
                status="pending",
            )
        ]

    async def run(self, user_input: str, session_id: str | None = None) -> AgentResponse:
        """
        执行完整状态机链路（占位）。

        @param user_input 用户输入
        @param session_id MCP 会话 ID
        """
        _ = session_id
        intent = self.recognize_intent(user_input)
        if intent.intent == "unknown":
            return AgentResponse.failure(
                msg="意图识别尚未接入，请直接调用 /api/tools/{ft_id} 进行 FT 查询",
                code=501,
            )
        return AgentResponse.failure(
            msg="状态机编排尚未实现，Phase 1 请使用 FT 接口",
            code=501,
        )
