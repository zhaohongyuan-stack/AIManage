"""FrManage 客户端 HTTP 错误体解析测试。"""

import pytest
import httpx

from clients.fr_manage import FrManageClient


@pytest.mark.asyncio
async def test_get_returns_frmanage_error_body_on_http_500(monkeypatch):
    """HTTP 500 但 body 含 FrManage JSON 时，应返回 body 而非抛异常。"""

    class MockResponse:
        status_code = 500

        @staticmethod
        def json():
            return {"code": 50302, "message": "数据库操作失败", "data": None}

    class MockClient:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def get(self, url, params=None):
            return MockResponse()

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: MockClient())

    client = FrManageClient()
    result = await client.get("/inventory/warning", {"pageNum": 1})
    assert result["code"] == 50302
    assert result["message"] == "数据库操作失败"
