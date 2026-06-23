"""
ft_query_inventory_list：查询库存列表。
"""

from __future__ import annotations

from typing import Any

from core.fr_transform import empty_page_summary, fr_result_to_agent
from core.response import AgentResponse, TableData
from tools.ft.base import BaseFTHandler

INVENTORY_LIST_HEADERS = ["商品名称", "分类", "库存数量", "单位", "成本单价", "库存总金额"]

INVENTORY_LIST_FIELDS = [
    "productName",
    "category",
    "stockQuantity",
    "unit",
    "unitCost",
    "totalCost",
]


class InventoryListFTHandler(BaseFTHandler):
    """
    库存列表 FT：GET /inventory/list。
    """

    tool_id = "ft_query_inventory_list"

    @property
    def api_path(self) -> str:
        return "/inventory/list"

    def build_response(self, fr_result: dict[str, Any], params: dict[str, Any]) -> AgentResponse:
        page_num = int(params.get("pageNum", 1))
        data = fr_result.get("data") or {}
        total = int(data.get("total") or 0)
        items = data.get("list") or []

        rows = [[item.get(field) for field in INVENTORY_LIST_FIELDS] for item in items]
        summary = empty_page_summary(total, page_num, label="库存记录")

        if params.get("productName"):
            summary = f"按商品名「{params['productName']}」筛选，{summary}"

        return fr_result_to_agent(
            fr_result,
            summary=summary,
            table=TableData(headers=INVENTORY_LIST_HEADERS, rows=rows),
        )
