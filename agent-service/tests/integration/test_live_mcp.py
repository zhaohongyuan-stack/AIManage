"""集成测试：MCP 会话与 FT 写入。"""

import pytest

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_mcp_session_ft_context_flow(live_agent, require_healthy_stack):
    """创建会话 → FT 写入 → 读取 context。"""
    create_resp = await live_agent.post("/api/mcp/session")
    assert create_resp.status_code == 200
    session_id = create_resp.json()["data"]["raw"]["session_id"]
    assert session_id.startswith("sess_")

    ft_resp = await live_agent.get(
        "/api/tools/ft_query_product",
        params={"pageNum": 1, "pageSize": 3, "sessionId": session_id},
    )
    assert ft_resp.status_code == 200
    assert ft_resp.json()["code"] == 0

    ctx_resp = await live_agent.get(f"/api/mcp/session/{session_id}/context")
    assert ctx_resp.status_code == 200
    steps = ctx_resp.json()["data"]["raw"]["steps"]
    assert len(steps) >= 1
    assert steps[-1]["step"] == "ft_query_product"


@pytest.mark.asyncio
async def test_mcp_rules(live_agent, require_healthy_stack):
    resp = await live_agent.get("/api/mcp/rules")
    assert resp.status_code == 200
    assert resp.json()["code"] == 0
