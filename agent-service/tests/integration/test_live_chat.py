"""集成测试：Chat 全链路（含真实 DeepSeek 调用）。"""

import os

import pytest

pytestmark = [pytest.mark.integration, pytest.mark.slow]


@pytest.fixture
def require_deepseek_key(integration_enabled):
    """Chat 集成需要 DeepSeek API Key。"""
    if not os.getenv("DEEPSEEK_API_KEY"):
        pytest.skip("未配置 DEEPSEEK_API_KEY，跳过 Chat 集成测试")


@pytest.mark.asyncio
async def test_chat_stock_query(live_agent, require_healthy_stack, require_deepseek_key):
    """
    自然语言查库存：DeepSeek 意图识别 + FT 执行。

    耗时约 3～10 秒，标记为 slow。
    """
    resp = await live_agent.post(
        "/api/chat",
        json={"message": "帮我查一下库存列表，每页3条"},
        timeout=60.0,
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0, body.get("msg")
    raw = body["data"]["raw"]
    assert raw.get("intent") in ("stock_query", "inventory_warning_query")
    assert raw.get("session_id", "").startswith("sess_")
    assert "headers" in body["data"]["table"]
