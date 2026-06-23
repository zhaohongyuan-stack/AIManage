"""ft_query_inventory_list 单元测试。"""

import pytest

from clients.fr_manage import FrManageClient
from tools.ft.inventory_list import InventoryListFTHandler


class MockFrManageClient(FrManageClient):
    """测试用 FrManage 客户端。"""

    def __init__(self, response: dict):
        self._response = response

    async def get(self, path: str, params=None):
        assert path == "/inventory/list"
        return self._response

    def clamp_page_size(self, params):
        return dict(params)


@pytest.mark.asyncio
async def test_inventory_list_success():
    handler = InventoryListFTHandler()
    mock = MockFrManageClient(
        {
            "code": 200,
            "message": "操作成功",
            "data": {
                "total": 1,
                "pageNum": 1,
                "pageSize": 10,
                "list": [
                    {
                        "productName": "洗发水",
                        "category": "客房用品",
                        "stockQuantity": 120,
                        "unit": "瓶",
                        "unitCost": 4.1,
                        "totalCost": 492.0,
                    }
                ],
            },
        }
    )
    resp = await handler.execute({"productName": "洗发水"}, client=mock)
    assert resp.code == 0
    assert resp.data.table.headers == ["商品名称", "分类", "库存数量", "单位", "成本单价", "库存总金额"]
    assert resp.data.table.rows[0][0] == "洗发水"
    assert "洗发水" in resp.data.summary


@pytest.mark.asyncio
async def test_inventory_list_empty():
    handler = InventoryListFTHandler()
    mock = MockFrManageClient(
        {"code": 200, "message": "操作成功", "data": {"total": 0, "list": []}}
    )
    resp = await handler.execute({}, client=mock)
    assert resp.code == 0
    assert "未查询到" in resp.data.summary
