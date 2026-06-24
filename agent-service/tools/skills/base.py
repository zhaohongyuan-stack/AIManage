"""
Skill 基类与注册表。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from core.response import AgentResponse
from tools.skills.dept_consumption import DeptConsumptionSkill
from tools.skills.inventory_health import InventoryHealthSkill
from tools.skills.monthly_summary import MonthlySummarySkill
from tools.skills.supplier_compare import SupplierCompareSkill


class BaseSkill(ABC):
    """
    Skill 编排基类：多步 FT 调用 + 聚合。
    """

    skill_id: str = ""

    @abstractmethod
    async def execute(
        self,
        session_id: str,
        params: dict[str, Any],
        *,
        mcp=None,
        trace_id: str | None = None,
    ) -> AgentResponse:
        """
        执行 Skill 编排。

        @param session_id MCP 会话 ID
        @param params 业务参数（来自意图识别或 API 请求体）
        @param mcp MCP 管理器，用于写入 FT 步骤
        @param trace_id 请求追踪 ID
        """


SKILL_REGISTRY: dict[str, BaseSkill] = {
    "skill_dept_consumption": DeptConsumptionSkill(),
    "skill_inventory_health": InventoryHealthSkill(),
    "skill_supplier_compare": SupplierCompareSkill(),
    "skill_monthly_summary": MonthlySummarySkill(),
}
