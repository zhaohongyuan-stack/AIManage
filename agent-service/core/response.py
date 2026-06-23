"""
统一响应模型。

对外暴露 agent 格式 { code, msg, data }，与 FrManage { code: 200, message, data } 区分。
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class TableData(BaseModel):
    """结构化表格，便于前端扩展。"""

    headers: list[str] = Field(default_factory=list)
    rows: list[list[Any]] = Field(default_factory=list)


class AgentData(BaseModel):
    """agent 响应 data 段标准结构。"""

    summary: str = ""
    table: TableData = Field(default_factory=TableData)
    raw: Any = None


class AgentResponse(BaseModel):
    """agent-service 统一 HTTP 响应。"""

    code: int = 0
    msg: str = "成功"
    data: AgentData | dict[str, Any] | None = None

    @classmethod
    def success(
        cls,
        summary: str = "",
        table: TableData | None = None,
        raw: Any = None,
        msg: str = "成功",
    ) -> AgentResponse:
        """构造成功响应。"""
        return cls(
            code=0,
            msg=msg,
            data=AgentData(
                summary=summary,
                table=table or TableData(),
                raw=raw,
            ),
        )

    @classmethod
    def failure(cls, msg: str, code: int = 1) -> AgentResponse:
        """构造失败响应。"""
        return cls(code=code, msg=msg, data=None)


def fr_manage_success(result: dict[str, Any]) -> bool:
    """判断 FrManage Result 是否成功（code == 200）。"""
    return result.get("code") == 200
