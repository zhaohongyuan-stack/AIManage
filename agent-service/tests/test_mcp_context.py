"""MCP 上下文管理器单元测试。"""

import json

import pytest

from mcp.context_manager import MCPContextManager


class FakeRedis:
    """内存 Redis 替身。"""

    def __init__(self):
        self._store: dict[str, str] = {}

    async def ping(self):
        return True

    async def exists(self, key: str):
        return key in self._store

    async def get(self, key: str):
        return self._store.get(key)

    async def setex(self, key: str, ttl: int, value: str):
        _ = ttl
        self._store[key] = value

    async def aclose(self):
        pass


@pytest.fixture
def mcp_manager():
    manager = MCPContextManager()
    manager._redis = FakeRedis()
    return manager


@pytest.mark.asyncio
async def test_create_and_append(mcp_manager):
    session_id = await mcp_manager.create_session()
    assert session_id.startswith("sess_")
    await mcp_manager.append_result(session_id, "ft_query_inventory_list", {"code": 0})
    ctx = await mcp_manager.get_context(session_id)
    assert len(ctx["steps"]) == 1
    assert ctx["steps"][0]["step"] == "ft_query_inventory_list"


@pytest.mark.asyncio
async def test_session_exists(mcp_manager):
    session_id = await mcp_manager.create_session()
    assert await mcp_manager.session_exists(session_id)
    assert not await mcp_manager.session_exists("sess_not_exist")
