"""
ft_query_inbound_detail：查询入库单明细。

展示列（已确认）：入库单号、商品名称、实收数量、批次号、有效期。
"""

from __future__ import annotations

from typing import Any

from core.fr_transform import fr_result_to_agent
from core.response import AgentResponse, TableData
from tools.ft.base import BaseFTHandler
from tools.ft.detail_utils import require_id_param, rows_from_detail_items

INBOUND_DETAIL_HEADERS = ["入库单号", "商品名称", "实收数量", "批次号", "有效期"]

INBOUND_DETAIL_ITEM_FIELDS = [
    "productName",
    "actualQuantity",
    "batchNo",
    "expiryDate",
]


class InboundDetailFTHandler(BaseFTHandler):
    """
    入库单明细 FT：GET /inbound/detail?inboundId=。
    """

    tool_id = "ft_query_inbound_detail"

    @property
    def api_path(self) -> str:
        return "/inbound/detail"

    def normalize_params(self, params: dict[str, Any], client) -> dict[str, Any]:
        _ = client
        inbound_id = params.get("inboundId")
        if inbound_id is None or inbound_id == "":
            return {}
        return {"inboundId": inbound_id}

    async def execute(self, params: dict[str, Any], client=None, trace_id: str | None = None) -> AgentResponse:
        missing = require_id_param(params, "inboundId", "入库单ID")
        if missing:
            return missing
        return await super().execute(params, client=client, trace_id=trace_id)

    def build_response(self, fr_result: dict[str, Any], params: dict[str, Any]) -> AgentResponse:
        _ = params
        detail = fr_result.get("data") or {}
        doc_no = detail.get("inboundNo", "")
        items = detail.get("items") or []

        rows = rows_from_detail_items(doc_no, items, INBOUND_DETAIL_ITEM_FIELDS)
        summary = _build_summary(doc_no, rows)

        return fr_result_to_agent(
            fr_result,
            summary=summary,
            table=TableData(headers=INBOUND_DETAIL_HEADERS, rows=rows),
        )


def _build_summary(doc_no: str, rows: list) -> str:
    if not doc_no and not rows:
        return "未查询到入库单"
    if not rows:
        return f"入库单 {doc_no or '(未知)'} 无明细行"
    return f"入库单 {doc_no} 共 {len(rows)} 条明细"
