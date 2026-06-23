"""
ft_query_purchase_detail：查询采购单明细。

展示列（已确认）：采购单号、商品名称、数量、单价、金额。
明细行采购单号取自详情头 purchaseNo；raw 保留完整 PurchaseDetailVO。
"""

from __future__ import annotations

from typing import Any

from core.fr_transform import fr_result_to_agent
from core.response import AgentResponse, TableData
from tools.ft.base import BaseFTHandler

PURCHASE_DETAIL_HEADERS = ["采购单号", "商品名称", "数量", "单价", "金额"]

PURCHASE_DETAIL_ITEM_FIELDS = ["productName", "quantity", "unitPrice", "amount"]


class PurchaseDetailFTHandler(BaseFTHandler):
    """
    采购单明细 FT：GET /purchase/detail?purchaseId=。
    """

    tool_id = "ft_query_purchase_detail"

    @property
    def api_path(self) -> str:
        return "/purchase/detail"

    def normalize_params(self, params: dict[str, Any], client) -> dict[str, Any]:
        """仅传递 purchaseId，不使用分页参数。"""
        _ = client
        purchase_id = params.get("purchaseId")
        if purchase_id is None or purchase_id == "":
            return {}
        return {"purchaseId": purchase_id}

    async def execute(self, params: dict[str, Any], client=None, trace_id: str | None = None) -> AgentResponse:
        """purchaseId 必填校验。"""
        if params.get("purchaseId") is None or params.get("purchaseId") == "":
            return AgentResponse.failure(msg="采购单ID(purchaseId)不能为空", code=40001)
        return await super().execute(params, client=client, trace_id=trace_id)

    def build_response(self, fr_result: dict[str, Any], params: dict[str, Any]) -> AgentResponse:
        _ = params
        detail = fr_result.get("data") or {}
        purchase_no = detail.get("purchaseNo", "")
        items = detail.get("items") or []

        rows = [
            [purchase_no, *[item.get(field) for field in PURCHASE_DETAIL_ITEM_FIELDS]]
            for item in items
            if isinstance(item, dict)
        ]

        if not purchase_no and not fr_manage_has_data(fr_result):
            summary = "未查询到采购单"
        elif not rows:
            summary = f"采购单 {purchase_no or '(未知)'} 无明细行"
        else:
            summary = f"采购单 {purchase_no} 共 {len(rows)} 条明细"

        return fr_result_to_agent(
            fr_result,
            summary=summary,
            table=TableData(headers=PURCHASE_DETAIL_HEADERS, rows=rows),
        )


def fr_manage_has_data(fr_result: dict[str, Any]) -> bool:
    """详情接口成功且 data 非空。"""
    return fr_result.get("code") == 200 and bool(fr_result.get("data"))
