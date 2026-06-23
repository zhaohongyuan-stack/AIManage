"""
ft_query_inventory_warning：查询库存预警列表。
"""

from __future__ import annotations

from typing import Any

from core.fr_transform import empty_page_summary, fr_result_to_agent
from core.response import AgentResponse, TableData
from tools.ft.base import BaseFTHandler

INVENTORY_WARNING_HEADERS = ["商品名称", "当前库存", "预警阈值", "建议采购量"]

INVENTORY_WARNING_FIELDS = [
    "productName",
    "stockQuantity",
    "warningThreshold",
    "suggestPurchase",
]


class InventoryWarningFTHandler(BaseFTHandler):
    """
    库存预警 FT：GET /inventory/warning。
    """

    tool_id = "ft_query_inventory_warning"

    @property
    def api_path(self) -> str:
        return "/inventory/warning"

    def build_response(self, fr_result: dict[str, Any], params: dict[str, Any]) -> AgentResponse:
        page_num = int(params.get("pageNum", 1))
        data = fr_result.get("data") or {}
        total = int(data.get("total") or 0)
        items = data.get("list") or []

        rows = [[item.get(field) for field in INVENTORY_WARNING_FIELDS] for item in items]
        summary = empty_page_summary(total, page_num, label="预警商品")
        if total == 0:
            summary = "未查询到低于预警阈值的商品"

        return fr_result_to_agent(
            fr_result,
            summary=summary,
            table=TableData(headers=INVENTORY_WARNING_HEADERS, rows=rows),
        )
