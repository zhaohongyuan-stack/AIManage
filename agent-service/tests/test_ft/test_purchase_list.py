"""ft_query_purchase_list 单元测试。"""

import pytest

from clients.fr_manage import FrManageClient
from tools.ft.purchase_list import PurchaseListFTHandler


class MockFrManageClient(FrManageClient):
    def __init__(self, response: dict):
        self._response = response
        self._operator_id = 1

    async def get(self, path: str, params=None):
        assert path == "/purchase/list"
        assert params.get("operatorUserId") == 1
        return self._response

    def clamp_page_size(self, params):
        return dict(params)

    def inject_operator_user_id(self, params):
        params = dict(params)
        params["operatorUserId"] = self._operator_id
        return params


@pytest.mark.asyncio
async def test_purchase_list_success():
    handler = PurchaseListFTHandler()
    mock = MockFrManageClient(
        {
            "code": 200,
            "message": "操作成功",
            "data": {
                "total": 1,
                "list": [
                    {
                        "purchaseNo": "CG-20260617-001",
                        "statusName": "待审批",
                        "deptName": "客房部",
                        "supplierName": "沈阳测试酒店用品公司",
                        "applyTime": "2026-06-17 10:00:00",
                    }
                ],
            },
        }
    )
    resp = await handler.execute({}, client=mock)
    assert resp.code == 0
    assert resp.data.table.rows[0] == [
        "CG-20260617-001",
        "待审批",
        "客房部",
        "沈阳测试酒店用品公司",
        "2026-06-17 10:00:00",
    ]


@pytest.mark.asyncio
async def test_purchase_list_injects_operator_user_id():
    handler = PurchaseListFTHandler()
    captured = {}

    class CaptureClient(MockFrManageClient):
        async def get(self, path: str, params=None):
            captured.update(params or {})
            return {"code": 200, "message": "操作成功", "data": {"total": 0, "list": []}}

    await handler.execute({"pageNum": 1}, client=CaptureClient({}))
    assert captured.get("operatorUserId") == 1
