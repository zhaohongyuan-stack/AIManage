"""健康检查接口测试（需 mock Redis 时跳过集成项）。"""

import pytest


@pytest.mark.asyncio
async def test_root(client):
    response = await client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 0
