"""Chat 路由测试。"""

from unittest.mock import AsyncMock, patch

import pytest

from core.response import AgentResponse, AgentData, TableData


@pytest.mark.asyncio
async def test_chat_success(client):
    fake_mcp = client._transport.app.state.mcp
    fake_mcp.create_session = AsyncMock(return_value="sess_chat1")

    mock_response = AgentResponse.success(
        summary="共 3 条库存",
        table=TableData(headers=["商品"], rows=[["洗发水"]]),
        raw={"intent": "stock_query"},
    )

    with patch("api.routes.chat.StateMachineEngine") as mock_engine_cls:
        instance = mock_engine_cls.return_value
        instance.run = AsyncMock(return_value=mock_response)
        resp = await client.post("/api/chat", json={"message": "查库存"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    instance.run.assert_awaited_once()


@pytest.mark.asyncio
async def test_chat_with_session_id(client):
    mock_response = AgentResponse.success(summary="ok", raw={"session_id": "sess_existing"})

    with patch("api.routes.chat.StateMachineEngine") as mock_engine_cls:
        instance = mock_engine_cls.return_value
        instance.run = AsyncMock(return_value=mock_response)
        resp = await client.post(
            "/api/chat",
            json={"message": "查供应商", "sessionId": "sess_existing"},
        )

    assert resp.json()["code"] == 0
    call_kwargs = instance.run.await_args.kwargs
    assert call_kwargs["session_id"] == "sess_existing"


@pytest.mark.asyncio
async def test_chat_empty_message(client):
    resp = await client.post("/api/chat", json={"message": ""})
    assert resp.status_code == 422
