"""
ft_query_purchase_list：查询采购单列表。

展示列（已确认）：采购单号、状态（中文 statusName）、申请部门、供应商、创建时间。
注：FrManage PurchaseListItemVO 无 createTime，创建时间列取自 applyTime（申请时间）。
"""

from __future__ import annotations

from typing import Any

from clients.fr_manage import FrManageClient
from core.fr_transform import empty_page_summary, fr_result_to_agent
from core.response import AgentResponse, TableData
from tools.ft.base import BaseFTHandler

PURCHASE_LIST_HEADERS = ["采购单号", "状态", "申请部门", "供应商", "创建时间"]

PURCHASE_LIST_FIELDS = [
    "purchaseNo",
    "statusName",
    "deptName",
    "supplierName",
    "applyTime",
]


class PurchaseListFTHandler(BaseFTHandler):
    """
    采购单列表 FT：GET /purchase/list，必填 operatorUserId（自动注入 admin）。
    """

    tool_id = "ft_query_purchase_list"

    @property
    def api_path(self) -> str:
        return "/purchase/list"

    def normalize_params(self, params: dict[str, Any], client: FrManageClient) -> dict[str, Any]:
        """注入 operatorUserId 并限制 pageSize。"""
        normalized = super().normalize_params(params, client)
        return client.inject_operator_user_id(normalized)

    def build_response(self, fr_result: dict[str, Any], params: dict[str, Any]) -> AgentResponse:
        page_num = int(params.get("pageNum", 1))
        data = fr_result.get("data") or {}
        total = int(data.get("total") or 0)
        items = data.get("list") or []

        rows = [[item.get(field) for field in PURCHASE_LIST_FIELDS] for item in items]
        summary = empty_page_summary(total, page_num, label="采购单")

        if params.get("purchaseNo"):
            summary = f"按单号「{params['purchaseNo']}」筛选，{summary}"
        elif params.get("status") is not None:
            summary = f"按状态筛选，{summary}"

        return fr_result_to_agent(
            fr_result,
            summary=summary,
            table=TableData(headers=PURCHASE_LIST_HEADERS, rows=rows),
        )
