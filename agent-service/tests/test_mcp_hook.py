"""MCP hook 单元测试。"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from core.response import AgentResponse
from tools.ft.mcp_hook import append_ft_result_to_mcp


@pytest.mark.asyncio
async def test_append_failure_writes_mcp():
    mcp = MagicMock()
    mcp.session_exists = AsyncMock(return_value=True)
    mcp.append_result = AsyncMock()

    response = AgentResponse.failure(msg="查询超时", code=504)
    await append_ft_result_to_mcp(mcp, "sess_1", "ft_query_product", response)

    mcp.append_result.assert_awaited_once()
    payload = mcp.append_result.await_args.args[2]
    assert payload["ok"] is False
    assert payload["code"] == 504


@pytest.mark.asyncio
async def test_append_success_ok_flag():
    mcp = MagicMock()
    mcp.session_exists = AsyncMock(return_value=True)
    mcp.append_result = AsyncMock()

    response = AgentResponse.success(summary="ok")
    await append_ft_result_to_mcp(mcp, "sess_1", "ft_query_product", response)

    payload = mcp.append_result.await_args.args[2]
    assert payload["ok"] is True
