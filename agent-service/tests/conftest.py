"""pytest 配置与公共 fixture。"""

from unittest.mock import AsyncMock, MagicMock

import pytest
from httpx import ASGITransport, AsyncClient


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def client(monkeypatch):
    """
    异步测试客户端。
    Mock MCP Redis，避免单测依赖真实 Redis。
    """
    fake_mcp = MagicMock()
    fake_mcp.connect = AsyncMock()
    fake_mcp.close = AsyncMock()
    fake_mcp.ping = AsyncMock(return_value=True)

    monkeypatch.setattr("main.get_mcp_manager", lambda: fake_mcp)
    monkeypatch.setattr("mcp.context_manager.get_mcp_manager", lambda: fake_mcp)

    from main import create_app

    app = create_app()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
