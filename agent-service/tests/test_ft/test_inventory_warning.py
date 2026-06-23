"""ft_query_inventory_warning 单元测试。"""

import pytest

from clients.fr_manage import FrManageClient
from tools.ft.inventory_warning import InventoryWarningFTHandler


class MockFrManageClient(FrManageClient):
    def __init__(self, response: dict):
        self._response = response

    async def get(self, path: str, params=None):
        assert path == "/inventory/warning"
        return self._response

    def clamp_page_size(self, params):
        return dict(params)


@pytest.mark.asyncio
async def test_inventory_warning_success():
    handler = InventoryWarningFTHandler()
    mock = MockFrManageClient(
        {
            "code": 200,
            "message": "操作成功",
            "data": {
                "total": 1,
                "list": [
                    {
                        "productName": "瓶装洗发水",
                        "stockQuantity": 25,
                        "warningThreshold": 30,
                        "suggestPurchase": 35,
                    }
                ],
            },
        }
    )
    resp = await handler.execute({"pageNum": 1}, client=mock)
    assert resp.code == 0
    assert resp.data.table.rows[0] == ["瓶装洗发水", 25, 30, 35]


@pytest.mark.asyncio
async def test_inventory_warning_empty():
    handler = InventoryWarningFTHandler()
    mock = MockFrManageClient(
        {"code": 200, "message": "操作成功", "data": {"total": 0, "list": []}}
    )
    resp = await handler.execute({}, client=mock)
    assert resp.code == 0
    assert "未查询到低于预警" in resp.data.summary
