"""
明细类 FT 公共工具。
"""

from __future__ import annotations

from typing import Any

from core.response import AgentResponse


def require_id_param(params: dict[str, Any], field: str, label: str) -> AgentResponse | None:
    """
    校验详情类 FT 必填 ID 参数。

    @param params 请求参数
    @param field 字段名，如 purchaseId
    @param label 中文标签，用于错误提示
    @returns 缺失时返回失败响应，否则 None
    """
    if params.get(field) is None or params.get(field) == "":
        return AgentResponse.failure(msg=f"{label}({field})不能为空", code=40001)
    return None


def rows_from_detail_items(
    doc_no: str,
    items: list[Any],
    item_fields: list[str],
) -> list[list[Any]]:
    """
    将详情 items 转为 table 行，首列为单据号。

    @param doc_no 单号（采购/入库/领用）
    @param items 明细列表
    @param item_fields 明细字段顺序
    """
    rows: list[list[Any]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        rows.append([doc_no, *[item.get(field) for field in item_fields]])
    return rows
