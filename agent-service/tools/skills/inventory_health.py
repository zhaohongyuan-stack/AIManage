"""
skill_inventory_health：库存健康分析。

全量库存 + 预警列表对比，标记预警/积压/正常并汇总。
"""

from __future__ import annotations

from typing import Any

from core.response import AgentResponse, TableData
from tools.skills.skill_base import BaseSkill
from tools.skills.ft_helpers import (
    fetch_paginated_list,
    product_match_key,
    safe_float,
    safe_int,
)


class InventoryHealthSkill(BaseSkill):
    """库存健康 Skill。"""

    skill_id = "skill_inventory_health"

    async def execute(
        self,
        session_id: str,
        params: dict[str, Any],
        *,
        mcp=None,
        trace_id: str | None = None,
    ) -> AgentResponse:
        _ = session_id
        err, inventory_items = await fetch_paginated_list(
            "ft_query_inventory_list",
            {},
            trace_id=trace_id,
            mcp=mcp,
            session_id=session_id,
        )
        if err:
            return err

        err, warning_items = await fetch_paginated_list(
            "ft_query_inventory_warning",
            {},
            trace_id=trace_id,
            mcp=mcp,
            session_id=session_id,
        )
        if err:
            return err

        warning_keys = {product_match_key(w) for w in warning_items}

        normal_rows: list[list[Any]] = []
        warning_rows: list[list[Any]] = []
        backlog_rows: list[list[Any]] = []

        for item in inventory_items:
            key = product_match_key(item)
            name = item.get("productName", "")
            stock = safe_float(item.get("stockQuantity"))
            threshold = safe_float(item.get("warningThreshold"))
            if threshold <= 0:
                for w in warning_items:
                    if product_match_key(w) == key:
                        threshold = safe_float(w.get("warningThreshold"), threshold)
                        break

            row = [name, item.get("category", ""), stock, threshold, ""]

            if key in warning_keys or (threshold > 0 and stock <= threshold):
                row[4] = "预警"
                warning_rows.append(row)
            elif threshold > 0 and stock > threshold * 3:
                row[4] = "积压"
                backlog_rows.append(row)
            else:
                row[4] = "正常"
                normal_rows.append(row)

        total = len(inventory_items)
        w_count = len(warning_rows)
        b_count = len(backlog_rows)
        n_count = len(normal_rows)

        summary = (
            f"库存健康分析：共 {total} 个商品，"
            f"预警 {w_count} 个、积压 {b_count} 个、正常 {n_count} 个"
        )

        table_rows = (
            [[f"【预警】{r[0]}", r[1], r[2], r[3], r[4]] for r in warning_rows]
            + [[f"【积压】{r[0]}", r[1], r[2], r[3], r[4]] for r in backlog_rows]
        )
        if not table_rows and normal_rows:
            table_rows = [r for r in normal_rows[:10]]

        headers = ["商品名称", "分类", "当前库存", "预警阈值", "健康状态"]

        return AgentResponse.success(
            summary=summary,
            table=TableData(headers=headers, rows=table_rows),
            raw={
                "stats": {
                    "total": total,
                    "warning": w_count,
                    "backlog": b_count,
                    "normal": n_count,
                },
                "warning_list": warning_rows,
                "backlog_list": backlog_rows,
            },
        )
