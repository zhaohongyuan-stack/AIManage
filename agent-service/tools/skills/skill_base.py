"""
Skill 抽象基类。
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from core.response import AgentResponse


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
        @param params 业务参数
        @param mcp MCP 管理器
        @param trace_id 请求追踪 ID
        """
