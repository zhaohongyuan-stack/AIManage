"""MCP HTTP 路由测试。"""

from unittest.mock import AsyncMock, patch

import pytest


def _app_mcp(client):
    """从测试客户端取得 app.state.mcp。"""
    return client._transport.app.state.mcp


@pytest.mark.asyncio
async def test_create_mcp_session(client):
    fake_mcp = _app_mcp(client)
    fake_mcp.create_session = AsyncMock(return_value="sess_test123")

    resp = await client.post("/api/mcp/session")
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["raw"]["session_id"] == "sess_test123"


@pytest.mark.asyncio
async def test_get_mcp_context(client):
    fake_mcp = _app_mcp(client)
    fake_mcp.session_exists = AsyncMock(return_value=True)
    fake_mcp.get_context = AsyncMock(
        return_value={"steps": [{"step": "ft_query_product", "result": {"code": 0}}]}
    )

    resp = await client.get("/api/mcp/session/sess_test123/context")
    body = resp.json()
    assert body["code"] == 0
    assert len(body["data"]["raw"]["steps"]) == 1


@pytest.mark.asyncio
async def test_get_mcp_context_not_found(client):
    fake_mcp = _app_mcp(client)
    fake_mcp.session_exists = AsyncMock(return_value=False)

    resp = await client.get("/api/mcp/session/sess_missing/context")
    body = resp.json()
    assert body["code"] == 40404


@pytest.mark.asyncio
async def test_ft_with_session_id_appends(client):
    mock_fr = {
        "code": 200,
        "message": "操作成功",
        "data": {"total": 0, "list": []},
    }
    fake_mcp = _app_mcp(client)
    fake_mcp.session_exists = AsyncMock(return_value=True)
    fake_mcp.append_result = AsyncMock()

    with patch("tools.ft.base.FrManageClient") as mock_cls:
        instance = mock_cls.return_value
        instance.get = AsyncMock(return_value=mock_fr)
        instance.clamp_page_size = lambda p: p
        resp = await client.get(
            "/api/tools/ft_query_product",
            params={"sessionId": "sess_abc"},
        )

    assert resp.json()["code"] == 0
    fake_mcp.append_result.assert_awaited_once()
