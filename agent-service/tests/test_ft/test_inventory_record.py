"""ft_query_inventory_record 单元测试。"""

import pytest

from clients.fr_manage import FrManageClient
from tools.ft.inventory_record import InventoryRecordFTHandler


class MockFrManageClient(FrManageClient):
    def __init__(self, response: dict):
        self._response = response

    async def get(self, path: str, params=None):
        assert path == "/inventory/record"
        return self._response

    def clamp_page_size(self, params):
        return dict(params)


@pytest.mark.asyncio
async def test_inventory_record_success():
    handler = InventoryRecordFTHandler()
    mock = MockFrManageClient(
        {
            "code": 200,
            "message": "操作成功",
            "data": {
                "total": 1,
                "list": [
                    {
                        "productName": "一次性牙具套装",
                        "changeTypeName": "正常入库",
                        "changeQuantity": 98,
                        "afterQuantity": 98,
                        "relatedNo": "RK-20260617-001",
                        "createTime": "2026-06-17 10:30:00",
                    }
                ],
            },
        }
    )
    resp = await handler.execute({"changeType": 1}, client=mock)
    assert resp.code == 0
    assert resp.data.table.rows[0][1] == "正常入库"
