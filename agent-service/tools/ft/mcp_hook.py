"""
FT 执行后可选写入 MCP 会话。

成功与失败均写入，便于对话上下文排查。
"""

from __future__ import annotations

import logging
from typing import Any

from core.response import AgentResponse

logger = logging.getLogger(__name__)


async def append_ft_result_to_mcp(
    mcp,
    session_id: str | None,
    ft_id: str,
    response: AgentResponse,
) -> None:
    """
    若提供 sessionId，将 FT 执行结果（含失败）追加到 MCP 会话。

    @param mcp MCPContextManager 实例
    @param session_id 可选会话 ID
    @param ft_id 工具 ID
    @param response FT 执行响应
    """
    if not session_id:
        return
    if not await mcp.session_exists(session_id):
        logger.warning("MCP session not found, skip append: %s", session_id)
        return
    payload: dict[str, Any] = response.model_dump(mode="json")
    payload["ok"] = response.code == 0
    await mcp.append_result(session_id, ft_id, payload)
