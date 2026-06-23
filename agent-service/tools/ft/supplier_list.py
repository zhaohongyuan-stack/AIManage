"""
ft_query_supplier：查询供应商列表。
"""

from __future__ import annotations

from typing import Any

from core.fr_transform import empty_page_summary, fr_result_to_agent
from core.response import AgentResponse, TableData
from tools.ft.base import BaseFTHandler

SUPPLIER_LIST_HEADERS = ["供应商名称", "联系人", "联系电话", "地址"]

SUPPLIER_LIST_FIELDS = [
    "supplierName",
    "contactPerson",
    "contactPhone",
    "address",
]


class SupplierListFTHandler(BaseFTHandler):
    """
    供应商列表 FT：GET /supplier/list。
    """

    tool_id = "ft_query_supplier"

    @property
    def api_path(self) -> str:
        return "/supplier/list"

    def build_response(self, fr_result: dict[str, Any], params: dict[str, Any]) -> AgentResponse:
        page_num = int(params.get("pageNum", 1))
        data = fr_result.get("data") or {}
        total = int(data.get("total") or 0)
        items = data.get("list") or []

        rows = [[item.get(field) for field in SUPPLIER_LIST_FIELDS] for item in items]
        summary = empty_page_summary(total, page_num, label="供应商")

        if params.get("supplierName"):
            summary = f"按供应商名「{params['supplierName']}」筛选，{summary}"

        return fr_result_to_agent(
            fr_result,
            summary=summary,
            table=TableData(headers=SUPPLIER_LIST_HEADERS, rows=rows),
        )
