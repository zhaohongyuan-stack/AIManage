"""ft_query_supplier 单元测试。"""

import pytest

from clients.fr_manage import FrManageClient
from tools.ft.supplier_list import SupplierListFTHandler


class MockFrManageClient(FrManageClient):
    def __init__(self, response: dict):
        self._response = response

    async def get(self, path: str, params=None):
        assert path == "/supplier/list"
        return self._response

    def clamp_page_size(self, params):
        return dict(params)


@pytest.mark.asyncio
async def test_supplier_list_success():
    handler = SupplierListFTHandler()
    mock = MockFrManageClient(
        {
            "code": 200,
            "message": "操作成功",
            "data": {
                "total": 1,
                "list": [
                    {
                        "supplierName": "沈阳测试酒店用品公司",
                        "contactPerson": "张经理",
                        "contactPhone": "13800000001",
                        "address": "沈阳市和平区",
                    }
                ],
            },
        }
    )
    resp = await handler.execute({"supplierName": "沈阳"}, client=mock)
    assert resp.code == 0
    assert resp.data.table.rows[0][0] == "沈阳测试酒店用品公司"
