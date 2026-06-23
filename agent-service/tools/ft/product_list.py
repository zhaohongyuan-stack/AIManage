"""
ft_query_product：查询商品列表。

展示约定（已确认）：精简列 — 商品名称、分类、规格、单位；单页分页。
"""

from __future__ import annotations

from typing import Any

from core.fr_transform import empty_page_summary, fr_result_to_agent
from core.response import AgentResponse, TableData
from tools.ft.base import BaseFTHandler

PRODUCT_LIST_HEADERS = ["商品名称", "分类", "规格", "单位"]

PRODUCT_LIST_FIELDS = ["productName", "category", "spec", "unit"]


class ProductListFTHandler(BaseFTHandler):
    """
    商品列表 FT：GET /product/list。
    """

    tool_id = "ft_query_product"

    @property
    def api_path(self) -> str:
        return "/product/list"

    def build_response(self, fr_result: dict[str, Any], params: dict[str, Any]) -> AgentResponse:
        page_num = int(params.get("pageNum", 1))
        data = fr_result.get("data") or {}
        total = int(data.get("total") or 0)
        items = data.get("list") or []

        rows = [[item.get(field) for field in PRODUCT_LIST_FIELDS] for item in items]
        summary = empty_page_summary(total, page_num, label="商品记录")

        if params.get("productName"):
            summary = f"按商品名「{params['productName']}」筛选，{summary}"
        elif params.get("category"):
            summary = f"按分类「{params['category']}」筛选，{summary}"

        return fr_result_to_agent(
            fr_result,
            summary=summary,
            table=TableData(headers=PRODUCT_LIST_HEADERS, rows=rows),
        )
