"""ft_query_inbound_detail 单元测试。"""

import pytest

from clients.fr_manage import FrManageClient
from tools.ft.inbound_detail import InboundDetailFTHandler


class MockFrManageClient(FrManageClient):
    def __init__(self, response: dict):
        self._response = response

    async def get(self, path: str, params=None):
        assert path == "/inbound/detail"
        assert params == {"inboundId": 301}
        return self._response


@pytest.mark.asyncio
async def test_inbound_detail_success():
    handler = InboundDetailFTHandler()
    mock = MockFrManageClient(
        {
            "code": 200,
            "message": "操作成功",
            "data": {
                "inboundNo": "RK-20260617-001",
                "items": [
                    {
                        "productName": "一次性牙具套装",
                        "actualQuantity": 98,
                        "batchNo": "20260601-B01",
                        "expiryDate": "2027-06-01",
                    }
                ],
            },
        }
    )
    resp = await handler.execute({"inboundId": 301}, client=mock)
    assert resp.code == 0
    assert resp.data.table.rows[0] == [
        "RK-20260617-001",
        "一次性牙具套装",
        98,
        "20260601-B01",
        "2027-06-01",
    ]


@pytest.mark.asyncio
async def test_inbound_detail_missing_id():
    handler = InboundDetailFTHandler()
    resp = await handler.execute({})
    assert resp.code == 40001
