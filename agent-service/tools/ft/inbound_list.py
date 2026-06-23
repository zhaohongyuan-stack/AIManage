"""
ft_query_inbound_list：查询入库单列表。

展示列（已确认）：入库单号、状态（statusName）、入库类型（inboundTypeName）、
关联采购单号（purchaseNo）、创建时间（createTime）。
"""

from __future__ import annotations

from typing import Any

from core.fr_transform import empty_page_summary, fr_result_to_agent
from core.response import AgentResponse, TableData
from tools.ft.base import BaseFTHandler

INBOUND_LIST_HEADERS = ["入库单号", "状态", "入库类型", "关联采购单号", "创建时间"]

INBOUND_LIST_FIELDS = [
    "inboundNo",
    "statusName",
    "inboundTypeName",
    "purchaseNo",
    "createTime",
]


class InboundListFTHandler(BaseFTHandler):
    """
    入库单列表 FT：GET /inbound/list。
    """

    tool_id = "ft_query_inbound_list"

    @property
    def api_path(self) -> str:
        return "/inbound/list"

    def build_response(self, fr_result: dict[str, Any], params: dict[str, Any]) -> AgentResponse:
        page_num = int(params.get("pageNum", 1))
        data = fr_result.get("data") or {}
        total = int(data.get("total") or 0)
        items = data.get("list") or []

        rows = [[item.get(field) for field in INBOUND_LIST_FIELDS] for item in items]
        summary = empty_page_summary(total, page_num, label="入库单")

        if params.get("purchaseNo"):
            summary = f"按采购单号「{params['purchaseNo']}」筛选，{summary}"
        elif params.get("status") is not None:
            summary = f"按状态筛选，{summary}"
        elif params.get("inboundType") is not None:
            summary = f"按入库类型筛选，{summary}"

        return fr_result_to_agent(
            fr_result,
            summary=summary,
            table=TableData(headers=INBOUND_LIST_HEADERS, rows=rows),
        )
