"""
FrManage 响应 → agent 统一格式转换。
"""

from __future__ import annotations

from typing import Any

from core.response import AgentData, AgentResponse, TableData, fr_manage_success


def fr_result_to_agent(
    result: dict[str, Any],
    *,
    summary: str = "",
    table: TableData | None = None,
    success_msg: str = "成功",
) -> AgentResponse:
    """
    将 FrManage Result 转为 AgentResponse。

    @param result FrManage 原始 JSON
    @param summary 成功时的摘要文案
    @param table 表格数据
    @param success_msg agent msg 字段
    """
    if not fr_manage_success(result):
        fr_code = result.get("code", 1)
        message = result.get("message") or "查询失败"
        return AgentResponse.failure(msg=message, code=int(fr_code) if fr_code else 1)

    return AgentResponse.success(
        summary=summary,
        table=table,
        raw=result.get("data"),
        msg=success_msg,
    )


def empty_page_summary(total: int, page_num: int, label: str = "记录") -> str:
    """
    生成分页列表摘要文案。
    """
    if total == 0:
        return f"未查询到{label}"
    return f"共 {total} 条{label}（当前第 {page_num} 页）"
