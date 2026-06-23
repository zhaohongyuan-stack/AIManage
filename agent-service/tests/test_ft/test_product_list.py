"""ft_query_product 单元测试。"""

import pytest

from clients.fr_manage import FrManageClient
from tools.ft.product_list import ProductListFTHandler


class MockFrManageClient(FrManageClient):
    def __init__(self, response: dict):
        self._response = response

    async def get(self, path: str, params=None):
        assert path == "/product/list"
        return self._response

    def clamp_page_size(self, params):
        return dict(params)


@pytest.mark.asyncio
async def test_product_list_success():
    handler = ProductListFTHandler()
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
                        "productId": 301,
                        "productName": "一次性牙具套装",
                        "category": "客房用品",
                        "spec": "标准装",
                        "unit": "套",
                        "costPrice": 2.2,
                    }
                ],
            },
        }
    )
    resp = await handler.execute({"category": "客房用品"}, client=mock)
    assert resp.code == 0
    assert resp.data.table.headers == ["商品名称", "分类", "规格", "单位"]
    assert resp.data.table.rows[0] == ["一次性牙具套装", "客房用品", "标准装", "套"]
    assert "客房用品" in resp.data.summary


@pytest.mark.asyncio
async def test_product_list_empty():
    handler = ProductListFTHandler()
    mock = MockFrManageClient(
        {"code": 200, "message": "操作成功", "data": {"total": 0, "list": []}}
    )
    resp = await handler.execute({}, client=mock)
    assert resp.code == 0
    assert "未查询到" in resp.data.summary
