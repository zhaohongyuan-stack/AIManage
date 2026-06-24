"""
skill_dept_consumption：部门消耗排行。

遍历一级部门，汇总已出库领用单明细金额后降序排列。
"""

from __future__ import annotations

from typing import Any

from core.config import get_settings
from core.response import AgentResponse, TableData
from tools.skills.skill_base import BaseSkill
from tools.skills.ft_helpers import (
    default_time_range_days,
    extract_list_from_ft_response,
    fetch_ft_once,
    fetch_paginated_list,
    safe_float,
    safe_int,
)


class DeptConsumptionSkill(BaseSkill):
    """部门消耗排行 Skill。"""

    skill_id = "skill_dept_consumption"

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

        dept_resp = await fetch_ft_once(
            "ft_query_department",
            {},
            trace_id=trace_id,
            mcp=mcp,
            session_id=session_id,
        )
        if dept_resp.code != 0:
            return dept_resp

        _, tree = extract_list_from_ft_response(dept_resp)
        if not tree and isinstance(dept_resp.data.raw, list):
            tree = dept_resp.data.raw

        dept_filter = params.get("deptIds")
        if dept_filter is not None and not isinstance(dept_filter, list):
            dept_filter = [dept_filter]

        departments = []
        for node in tree:
            if not isinstance(node, dict):
                continue
            dept_id = node.get("id")
            if dept_filter and dept_id not in dept_filter:
                continue
            departments.append(
                {
                    "id": dept_id,
                    "name": node.get("deptName", ""),
                }
            )

        if not departments:
            return AgentResponse.failure(msg="未找到可分析的部门", code=40002)

        start_time = params.get("startTime")
        end_time = params.get("endTime")
        if not start_time or not end_time:
            start_time, end_time = default_time_range_days(
                safe_int(params.get("days"), 30)
            )

        rankings: list[dict[str, Any]] = []
        detail_calls = 0

        for dept in departments:
            list_params = {
                "deptId": dept["id"],
                "status": safe_int(params.get("status"), 3),
                "startTime": start_time,
                "endTime": end_time,
            }
            err, receives = await fetch_paginated_list(
                "ft_query_receive_list",
                list_params,
                trace_id=trace_id,
                mcp=mcp,
                session_id=session_id,
            )
            if err:
                return err

            total_qty = 0.0
            total_amount = 0.0
            receive_count = 0

            for recv in receives:
                if detail_calls >= max_details:
                    break
                receive_id = recv.get("receiveId") or recv.get("id")
                if receive_id is None:
                    continue
                detail_resp = await fetch_ft_once(
                    "ft_query_receive_detail",
                    {"receiveId": receive_id},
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
                items = detail.get("items") or []
                receive_count += 1
                for item in items:
                    if not isinstance(item, dict):
                        continue
                    total_qty += safe_float(item.get("quantity"))
                    total_amount += safe_float(item.get("amount"))

            rankings.append(
                {
                    "deptId": dept["id"],
                    "deptName": dept["name"],
                    "receiveCount": receive_count,
                    "totalQuantity": round(total_qty, 2),
                    "totalAmount": round(total_amount, 2),
                }
            )

        rankings.sort(key=lambda x: x["totalAmount"], reverse=True)

        top_n = params.get("topN")
        if top_n is not None:
            rankings = rankings[: safe_int(top_n, len(rankings))]

        rows = [
            [
                idx,
                r["deptName"],
                r["receiveCount"],
                r["totalQuantity"],
                r["totalAmount"],
            ]
            for idx, r in enumerate(rankings, start=1)
        ]

        summary = (
            f"部门消耗排行（{start_time[:10]} ~ {end_time[:10]}）："
            f"共分析 {len(departments)} 个部门，"
            f"展示前 {len(rankings)} 名"
        )
        if detail_calls >= max_details:
            summary += f"（已达明细遍历上限 {max_details}）"

        return AgentResponse.success(
            summary=summary,
            table=TableData(
                headers=["排名", "部门", "领用单数", "领用总数量", "领用总金额"],
                rows=rows,
            ),
            raw={
                "rankings": rankings,
                "timeRange": {"startTime": start_time, "endTime": end_time},
                "detailCalls": detail_calls,
            },
        )
