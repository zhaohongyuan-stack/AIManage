"""集成测试：健康检查与根路径。"""

import pytest

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_health_all_ok(live_agent, require_healthy_stack):
    """三项依赖均应连通。"""
    body = require_healthy_stack
    assert body["checks"]["agent"] == "ok"
    assert body["checks"]["redis"] == "ok"
    assert body["checks"]["fr_manage"] == "ok"


@pytest.mark.asyncio
async def test_root(live_agent, integration_enabled):
    resp = await live_agent.get("/")
    assert resp.status_code == 200
    assert resp.json()["code"] == 0
