"""
Skill 编排公共工具：分页拉取 FT 数据、MCP 步骤写入。
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from core.config import get_settings
from core.response import AgentResponse
from tools.ft.executor import execute_ft
from tools.ft.mcp_hook import append_ft_result_to_mcp

logger = logging.getLogger(__name__)


def extract_list_from_ft_response(response: AgentResponse) -> tuple[int, list[dict[str, Any]]]:
    """
    从 FT 成功响应中解析分页列表。

    @param response FT 执行结果
    @returns (total, list)
    """
    if response.code != 0 or response.data is None:
        return 0, []
    raw = response.data.raw
    if isinstance(raw, list):
        return len(raw), [x for x in raw if isinstance(x, dict)]
    if isinstance(raw, dict):
        items = raw.get("list") or []
        total = int(raw.get("total") or len(items))
        return total, [x for x in items if isinstance(x, dict)]
    return 0, []


async def fetch_paginated_list(
    ft_id: str,
    base_params: dict[str, Any] | None = None,
    *,
    trace_id: str | None = None,
    mcp=None,
    session_id: str | None = None,
) -> tuple[AgentResponse | None, list[dict[str, Any]]]:
    """
    自动分页拉取列表类 FT 全量数据（受配置 max 限制）。

    @param ft_id FT ID
    @param base_params 基础 Query 参数
    @returns (首个失败响应或 None, 合并后的 list)
    """
    settings = get_settings()
    limits = settings.limits
    page_size = limits.max_page_size
    max_pages = limits.max_auto_pagination_pages
    max_rows = limits.max_auto_pagination_rows

    params_base = dict(base_params or {})
    all_items: list[dict[str, Any]] = []
    total = 0

    for page in range(1, max_pages + 1):
        params = {**params_base, "pageNum": page, "pageSize": page_size}
        resp = await execute_ft(ft_id, params, trace_id=trace_id)
        if mcp and session_id:
            await append_ft_result_to_mcp(mcp, session_id, ft_id, resp)
        if resp.code != 0:
            return resp, all_items

        total, items = extract_list_from_ft_response(resp)
        all_items.extend(items)
        if len(all_items) >= total or len(items) < page_size:
            break
        if len(all_items) >= max_rows:
            logger.warning("fetch_paginated_list hit max_rows=%s ft=%s", max_rows, ft_id)
            break

    return None, all_items


async def fetch_ft_once(
    ft_id: str,
    params: dict[str, Any] | None = None,
    *,
    trace_id: str | None = None,
    mcp=None,
    session_id: str | None = None,
) -> AgentResponse:
    """
    执行单次 FT 并可选写入 MCP。

    @param ft_id FT ID
    @param params Query 参数
    @returns FT 响应
    """
    resp = await execute_ft(ft_id, params or {}, trace_id=trace_id)
    if mcp and session_id:
        await append_ft_result_to_mcp(mcp, session_id, ft_id, resp)
    return resp


def safe_float(value: Any, default: float = 0.0) -> float:
    """安全转 float。"""
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def safe_int(value: Any, default: int = 0) -> int:
    """安全转 int。"""
    try:
        if value is None:
            return default
        return int(value)
    except (TypeError, ValueError):
        return default


def product_match_key(item: dict[str, Any]) -> str:
    """
    商品匹配键：优先 productId，否则 productName。

    @param item 库存/商品字典
    @returns 唯一键字符串
    """
    pid = item.get("productId")
    if pid is not None:
        return f"id:{pid}"
    return f"name:{item.get('productName', '')}"


def default_time_range_days(days: int = 30) -> tuple[str, str]:
    """
    生成默认时间范围 ISO 字符串（最近 N 天）。

    @param days 天数
    @returns (startTime, endTime)
    """
    end = datetime.now()
    start = end - timedelta(days=days)
    fmt = "%Y-%m-%dT%H:%M:%S"
    return start.strftime(fmt), end.strftime(fmt)


def month_key_from_time(text: str) -> str:
    """
    从时间字符串提取 YYYY-MM。

    @param text 如 2026-06-17 10:30:00
    @returns 月份键
    """
    if not text:
        return "unknown"
    return text[:7] if len(text) >= 7 else text
