"""
ft_query_receive_detail：查询领用单明细。

展示列（本步未单独确认，与采购明细风格对齐）：
领用单号、商品名称、数量、单价、金额。
"""

from __future__ import annotations

from typing import Any

from core.fr_transform import fr_result_to_agent
from core.response import AgentResponse, TableData
from tools.ft.base import BaseFTHandler
from tools.ft.detail_utils import require_id_param, rows_from_detail_items

RECEIVE_DETAIL_HEADERS = ["领用单号", "商品名称", "数量", "单价", "金额"]

RECEIVE_DETAIL_ITEM_FIELDS = ["productName", "quantity", "unitPrice", "amount"]


class ReceiveDetailFTHandler(BaseFTHandler):
    """
    领用单明细 FT：GET /receive/detail?receiveId=。
    """

    tool_id = "ft_query_receive_detail"

    @property
    def api_path(self) -> str:
        return "/receive/detail"

    def normalize_params(self, params: dict[str, Any], client) -> dict[str, Any]:
        _ = client
        receive_id = params.get("receiveId")
        if receive_id is None or receive_id == "":
            return {}
        return {"receiveId": receive_id}

    async def execute(self, params: dict[str, Any], client=None, trace_id: str | None = None) -> AgentResponse:
        missing = require_id_param(params, "receiveId", "领用单ID")
        if missing:
            return missing
        return await super().execute(params, client=client, trace_id=trace_id)

    def build_response(self, fr_result: dict[str, Any], params: dict[str, Any]) -> AgentResponse:
        _ = params
        detail = fr_result.get("data") or {}
        doc_no = detail.get("receiveNo", "")
        items = detail.get("items") or []

        rows = rows_from_detail_items(doc_no, items, RECEIVE_DETAIL_ITEM_FIELDS)
        summary = _build_summary(doc_no, rows)

        return fr_result_to_agent(
            fr_result,
            summary=summary,
            table=TableData(headers=RECEIVE_DETAIL_HEADERS, rows=rows),
        )


def _build_summary(doc_no: str, rows: list) -> str:
    if not doc_no and not rows:
        return "未查询到领用单"
    if not rows:
        return f"领用单 {doc_no or '(未知)'} 无明细行"
    return f"领用单 {doc_no} 共 {len(rows)} 条明细"
