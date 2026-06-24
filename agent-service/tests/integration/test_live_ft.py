"""集成测试：FT 真实调用 FrManage。"""

import pytest

pytestmark = pytest.mark.integration


@pytest.mark.asyncio
async def test_list_tools(live_agent, require_healthy_stack):
    resp = await live_agent.get("/api/tools")
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    implemented = body["data"]["raw"]["implemented_ft"]
    assert len(implemented) == 12


@pytest.mark.asyncio
async def test_inventory_list(live_agent, require_healthy_stack):
    resp = await live_agent.get(
        "/api/tools/ft_query_inventory_list",
        params={"pageNum": 1, "pageSize": 5},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert "headers" in body["data"]["table"]
    assert isinstance(body["data"]["table"]["rows"], list)


@pytest.mark.asyncio
async def test_department_tree(live_agent, require_healthy_stack):
    resp = await live_agent.get("/api/tools/ft_query_department")
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0


@pytest.mark.asyncio
async def test_fr_manage_direct(live_fr_manage, integration_enabled):
    """直连 FrManage 基线探测。"""
    resp = await live_fr_manage.get("/dict/categories")
    assert resp.status_code == 200
    assert resp.json().get("code") == 200
