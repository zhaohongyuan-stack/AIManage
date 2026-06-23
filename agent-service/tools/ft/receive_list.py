"""
ft_query_receive_list：查询领用单列表。

展示列（本步未单独确认，与采购列表风格对齐）：
领用单号、状态（statusName）、申请部门、申请人、申请时间。
"""

from __future__ import annotations

from typing import Any

from core.fr_transform import empty_page_summary, fr_result_to_agent
from core.response import AgentResponse, TableData
from tools.ft.base import BaseFTHandler

RECEIVE_LIST_HEADERS = ["领用单号", "状态", "申请部门", "申请人", "申请时间"]

RECEIVE_LIST_FIELDS = [
    "receiveNo",
    "statusName",
    "deptName",
    "applyUserRealName",
    "applyTime",
]


class ReceiveListFTHandler(BaseFTHandler):
    """
    领用单列表 FT：GET /receive/list。
    """

    tool_id = "ft_query_receive_list"

    @property
    def api_path(self) -> str:
        return "/receive/list"

    def build_response(self, fr_result: dict[str, Any], params: dict[str, Any]) -> AgentResponse:
        page_num = int(params.get("pageNum", 1))
        data = fr_result.get("data") or {}
        total = int(data.get("total") or 0)
        items = data.get("list") or []

        rows = [[item.get(field) for field in RECEIVE_LIST_FIELDS] for item in items]
        summary = empty_page_summary(total, page_num, label="领用单")

        if params.get("deptId") is not None:
            summary = f"按部门筛选，{summary}"
        elif params.get("status") is not None:
            summary = f"按状态筛选，{summary}"
        elif params.get("applyUserId") is not None:
            summary = f"按申请人筛选，{summary}"

        return fr_result_to_agent(
            fr_result,
            summary=summary,
            table=TableData(headers=RECEIVE_LIST_HEADERS, rows=rows),
        )
