"""
ft_query_inventory_record：查询库存变动流水。
"""

from __future__ import annotations

from typing import Any

from core.fr_transform import empty_page_summary, fr_result_to_agent
from core.response import AgentResponse, TableData
from tools.ft.base import BaseFTHandler

INVENTORY_RECORD_HEADERS = [
    "商品名称",
    "变动类型",
    "变动数量",
    "变动后库存",
    "关联单据号",
    "操作时间",
]

INVENTORY_RECORD_FIELDS = [
    "productName",
    "changeTypeName",
    "changeQuantity",
    "afterQuantity",
    "relatedNo",
    "createTime",
]


class InventoryRecordFTHandler(BaseFTHandler):
    """
    库存流水 FT：GET /inventory/record。
    """

    tool_id = "ft_query_inventory_record"

    @property
    def api_path(self) -> str:
        return "/inventory/record"

    def build_response(self, fr_result: dict[str, Any], params: dict[str, Any]) -> AgentResponse:
        page_num = int(params.get("pageNum", 1))
        data = fr_result.get("data") or {}
        total = int(data.get("total") or 0)
        items = data.get("list") or []

        rows = [[item.get(field) for field in INVENTORY_RECORD_FIELDS] for item in items]
        summary = empty_page_summary(total, page_num, label="库存流水")

        if params.get("productId") is not None:
            summary = f"按商品ID {params['productId']} 筛选，{summary}"
        elif params.get("changeType") is not None:
            summary = f"按变动类型筛选，{summary}"

        return fr_result_to_agent(
            fr_result,
            summary=summary,
            table=TableData(headers=INVENTORY_RECORD_HEADERS, rows=rows),
        )
