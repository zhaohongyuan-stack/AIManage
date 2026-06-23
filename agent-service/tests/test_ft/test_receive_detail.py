"""ft_query_receive_detail 单元测试。"""

import pytest

from clients.fr_manage import FrManageClient
from tools.ft.receive_detail import ReceiveDetailFTHandler


class MockFrManageClient(FrManageClient):
    def __init__(self, response: dict):
        self._response = response

    async def get(self, path: str, params=None):
        assert path == "/receive/detail"
        assert params == {"receiveId": 201}
        return self._response


@pytest.mark.asyncio
async def test_receive_detail_success():
    handler = ReceiveDetailFTHandler()
    mock = MockFrManageClient(
        {
            "code": 200,
            "message": "操作成功",
            "data": {
                "receiveNo": "LY-20260617-001",
                "items": [
                    {
                        "productName": "一次性牙具套装",
                        "quantity": 50,
                        "unitPrice": 2.2,
                        "amount": 110.0,
                    }
                ],
            },
        }
    )
    resp = await handler.execute({"receiveId": 201}, client=mock)
    assert resp.code == 0
    assert resp.data.table.rows[0] == [
        "LY-20260617-001",
        "一次性牙具套装",
        50,
        2.2,
        110.0,
    ]


@pytest.mark.asyncio
async def test_receive_detail_missing_id():
    handler = ReceiveDetailFTHandler()
    resp = await handler.execute({})
    assert resp.code == 40001
