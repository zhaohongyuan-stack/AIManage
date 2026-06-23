"""ft_query_purchase_detail 单元测试。"""

import pytest

from clients.fr_manage import FrManageClient
from tools.ft.purchase_detail import PurchaseDetailFTHandler


class MockFrManageClient(FrManageClient):
    def __init__(self, response: dict):
        self._response = response

    async def get(self, path: str, params=None):
        assert path == "/purchase/detail"
        assert params == {"purchaseId": 101}
        return self._response


@pytest.mark.asyncio
async def test_purchase_detail_success():
    handler = PurchaseDetailFTHandler()
    mock = MockFrManageClient(
        {
            "code": 200,
            "message": "操作成功",
            "data": {
                "purchaseId": 101,
                "purchaseNo": "CG-20260617-001",
                "items": [
                    {
                        "productName": "一次性牙具套装",
                        "quantity": 100,
                        "unitPrice": 2.2,
                        "amount": 220.0,
                    },
                    {
                        "productName": "瓶装洗发水",
                        "quantity": 50,
                        "unitPrice": 4.1,
                        "amount": 205.0,
                    },
                ],
            },
        }
    )
    resp = await handler.execute({"purchaseId": 101}, client=mock)
    assert resp.code == 0
    assert len(resp.data.table.rows) == 2
    assert resp.data.table.rows[0] == [
        "CG-20260617-001",
        "一次性牙具套装",
        100,
        2.2,
        220.0,
    ]
    assert "2 条明细" in resp.data.summary
    assert resp.data.raw["purchaseNo"] == "CG-20260617-001"


@pytest.mark.asyncio
async def test_purchase_detail_missing_purchase_id():
    handler = PurchaseDetailFTHandler()
    resp = await handler.execute({})
    assert resp.code == 40001
    assert "purchaseId" in resp.msg
