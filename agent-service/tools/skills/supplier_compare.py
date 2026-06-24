"""
skill_supplier_compare：供应商供货对比。

按供应商汇总已入库采购单明细金额，降序排行。
"""

from __future__ import annotations

from typing import Any

from core.config import get_settings
from core.response import AgentResponse, TableData
from tools.skills.skill_base import BaseSkill
from tools.skills.ft_helpers import (
    fetch_ft_once,
    fetch_paginated_list,
    safe_float,
    safe_int,
)


class SupplierCompareSkill(BaseSkill):
    """供应商对比 Skill。"""

    skill_id = "skill_supplier_compare"

    async def execute(
        self,
        session_id: str,
        params: dict[str, Any],
        *,
        mcp=None,
        trace_id: str | None = None,
    ) -> AgentResponse:
        _ = session_id
        limits = get_settings().limits
        max_details = limits.max_detail_traversal
        purchase_status = safe_int(params.get("purchaseStatus"), 4)

        err, suppliers = await fetch_paginated_list(
            "ft_query_supplier",
            {},
            trace_id=trace_id,
            mcp=mcp,
            session_id=session_id,
        )
        if err:
            return err

        err, all_purchases = await fetch_paginated_list(
            "ft_query_purchase_list",
            {"status": purchase_status},
            trace_id=trace_id,
            mcp=mcp,
            session_id=session_id,
        )
        if err:
            return err

        supplier_filter = params.get("supplierNames")
        if supplier_filter is not None and not isinstance(supplier_filter, list):
            supplier_filter = [supplier_filter]

        target_suppliers = suppliers
        if supplier_filter:
            names = {str(n) for n in supplier_filter}
            target_suppliers = [
                s for s in suppliers if s.get("supplierName") in names
            ]

        rankings: list[dict[str, Any]] = []
        detail_calls = 0

        for supplier in target_suppliers:
            s_name = supplier.get("supplierName", "")
            matched = [
                p
                for p in all_purchases
                if (p.get("supplierName") or "") == s_name
            ]
            order_count = len(matched)
            total_amount = 0.0

            for purchase in matched:
                if detail_calls >= max_details:
                    break
                purchase_id = purchase.get("purchaseId") or purchase.get("id")
                if purchase_id is None:
                    continue
                detail_resp = await fetch_ft_once(
                    "ft_query_purchase_detail",
                    {"purchaseId": purchase_id},
                    trace_id=trace_id,
                    mcp=mcp,
                    session_id=session_id,
                )
                detail_calls += 1
                if detail_resp.code != 0:
                    continue
                detail = detail_resp.data.raw if detail_resp.data else {}
                if not isinstance(detail, dict):
                    continue
                for item in detail.get("items") or []:
                    if isinstance(item, dict):
                        total_amount += safe_float(item.get("amount"))

            rankings.append(
                {
                    "supplierName": s_name,
                    "purchaseCount": order_count,
                    "totalAmount": round(total_amount, 2),
                }
            )

        rankings.sort(key=lambda x: x["totalAmount"], reverse=True)

        top_n = params.get("topN")
        if top_n is not None:
            rankings = rankings[: safe_int(top_n, len(rankings))]

        rows = [
            [idx, r["supplierName"], r["purchaseCount"], r["totalAmount"]]
            for idx, r in enumerate(rankings, start=1)
        ]

        summary = (
            f"供应商供货对比（采购单状态=已入库）："
            f"共 {len(target_suppliers)} 家供应商，展示 {len(rankings)} 条排行"
        )
        if detail_calls >= max_details:
            summary += f"（已达明细遍历上限 {max_details}）"

        return AgentResponse.success(
            summary=summary,
            table=TableData(
                headers=["排名", "供应商名称", "采购单数", "总金额"],
                rows=rows,
            ),
            raw={"rankings": rankings, "detailCalls": detail_calls},
        )
