"""
Skill 基类（占位）。

业务聚合逻辑待产品方指导书，子类仅预留 execute 入口。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from core.response import AgentResponse


class BaseSkill(ABC):
    """
    Skill 编排基类：多步 FT 调用 + 聚合。Phase 1 不实现具体业务。
    """

    skill_id: str = ""

    @abstractmethod
    async def execute(self, session_id: str, params: dict[str, Any]) -> AgentResponse:
        """
        执行 Skill 编排。

        @param session_id MCP 会话 ID
        @param params 业务参数
        """

    async def not_configured(self) -> AgentResponse:
        """指导书未到位时的统一占位响应。"""
        return AgentResponse.failure(
            msg=f"Skill [{self.skill_id}] 业务逻辑待指导书配置，当前不可用",
            code=501,
        )


class DeptConsumptionSkill(BaseSkill):
    skill_id = "skill_dept_consumption"

    async def execute(self, session_id: str, params: dict[str, Any]) -> AgentResponse:
        _ = session_id, params
        return await self.not_configured()


class InventoryHealthSkill(BaseSkill):
    skill_id = "skill_inventory_health"

    async def execute(self, session_id: str, params: dict[str, Any]) -> AgentResponse:
        _ = session_id, params
        return await self.not_configured()


class SupplierCompareSkill(BaseSkill):
    skill_id = "skill_supplier_compare"

    async def execute(self, session_id: str, params: dict[str, Any]) -> AgentResponse:
        _ = session_id, params
        return await self.not_configured()


class MonthlySummarySkill(BaseSkill):
    skill_id = "skill_monthly_summary"

    async def execute(self, session_id: str, params: dict[str, Any]) -> AgentResponse:
        _ = session_id, params
        return await self.not_configured()


SKILL_REGISTRY: dict[str, BaseSkill] = {
    "skill_dept_consumption": DeptConsumptionSkill(),
    "skill_inventory_health": InventoryHealthSkill(),
    "skill_supplier_compare": SupplierCompareSkill(),
    "skill_monthly_summary": MonthlySummarySkill(),
}
