"""
skill_monthly_summary：月度出入库汇总。

最近 6 个月库存流水按月份汇总入库/出库量及净变动。
"""

from __future__ import annotations

from collections import defaultdict
from datetime import datetime
from typing import Any

from core.response import AgentResponse, TableData
from tools.skills.skill_base import BaseSkill
from tools.skills.ft_helpers import (
    fetch_paginated_list,
    month_key_from_time,
    safe_float,
    safe_int,
)


def _six_month_range() -> tuple[str, str]:
    """当前月起往前 6 个自然月的起止时间。"""
    now = datetime.now()
    year, month = now.year, now.month
    month -= 5
    while month <= 0:
        month += 12
        year -= 1
    start = datetime(year, month, 1, 0, 0, 0)
    end = now.replace(hour=23, minute=59, second=59)
    fmt = "%Y-%m-%dT%H:%M:%S"
    return start.strftime(fmt), end.strftime(fmt)


class MonthlySummarySkill(BaseSkill):
    """月度出入库汇总 Skill。"""

    skill_id = "skill_monthly_summary"

    async def execute(
        self,
        session_id: str,
        params: dict[str, Any],
        *,
        mcp=None,
        trace_id: str | None = None,
    ) -> AgentResponse:
        _ = session_id
        months = safe_int(params.get("months"), 6)
        _ = months
        include_category = bool(params.get("includeCategoryDetail", False))

        if params.get("startTime") and params.get("endTime"):
            start_time = params["startTime"]
            end_time = params["endTime"]
        else:
            start_time, end_time = _six_month_range()

        err, records = await fetch_paginated_list(
            "ft_query_inventory_record",
            {"startTime": start_time, "endTime": end_time},
            trace_id=trace_id,
            mcp=mcp,
            session_id=session_id,
        )
        if err:
            return err

        month_in: dict[str, float] = defaultdict(float)
        month_out: dict[str, float] = defaultdict(float)
        category_month: dict[str, dict[str, dict[str, float]]] = defaultdict(
            lambda: defaultdict(lambda: {"in": 0.0, "out": 0.0})
        )

        for rec in records:
            month = month_key_from_time(str(rec.get("createTime", "")))
            change_type = rec.get("changeType")
            if change_type is None:
                name = str(rec.get("changeTypeName", ""))
                if "入库" in name:
                    change_type = 1
                elif "出库" in name:
                    change_type = 2
                else:
                    continue

            qty = abs(safe_float(rec.get("changeQuantity")))
            category = rec.get("category") or rec.get("productCategory") or "未分类"

            if change_type == 1:
                month_in[month] += qty
                if include_category:
                    category_month[category][month]["in"] += qty
            elif change_type == 2:
                month_out[month] += qty
                if include_category:
                    category_month[category][month]["out"] += qty

        all_months = sorted(set(month_in.keys()) | set(month_out.keys()))
        rows: list[list[Any]] = []
        for m in all_months:
            inbound = round(month_in.get(m, 0), 2)
            outbound = round(month_out.get(m, 0), 2)
            net = round(inbound - outbound, 2)
            rows.append([m, inbound, outbound, net])

        summary = (
            f"最近出入库月度汇总（{start_time[:10]} ~ {end_time[:10]}）："
            f"共 {len(records)} 条流水，覆盖 {len(all_months)} 个月"
        )

        raw: dict[str, Any] = {
            "timeRange": {"startTime": start_time, "endTime": end_time},
            "recordCount": len(records),
            "monthly": [
                {
                    "month": r[0],
                    "inbound": r[1],
                    "outbound": r[2],
                    "net": r[3],
                }
                for r in rows
            ],
        }

        if include_category and category_month:
            raw["byCategory"] = {
                cat: dict(months_data)
                for cat, months_data in category_month.items()
            }

        return AgentResponse.success(
            summary=summary,
            table=TableData(
                headers=["月份", "入库总量", "出库总量", "净变动"],
                rows=rows,
            ),
            raw=raw,
        )
