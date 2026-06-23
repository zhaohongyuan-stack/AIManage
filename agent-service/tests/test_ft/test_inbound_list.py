"""ft_query_inbound_list 单元测试。"""

import pytest

from clients.fr_manage import FrManageClient
from tools.ft.inbound_list import InboundListFTHandler


class MockFrManageClient(FrManageClient):
    def __init__(self, response: dict):
        self._response = response

    async def get(self, path: str, params=None):
        assert path == "/inbound/list"
        return self._response

    def clamp_page_size(self, params):
        return dict(params)


@pytest.mark.asyncio
async def test_inbound_list_success():
    handler = InboundListFTHandler()
    mock = MockFrManageClient(
        {
            "code": 200,
            "message": "操作成功",
            "data": {
                "total": 1,
                "list": [
                    {
                        "inboundNo": "RK-20260617-001",
                        "statusName": "待验收",
                        "inboundTypeName": "常规入库",
                        "purchaseNo": "CG-20260617-001",
                        "createTime": "2026-06-17 14:00:00",
                    }
                ],
            },
        }
    )
    resp = await handler.execute({"status": 1}, client=mock)
    assert resp.code == 0
    assert resp.data.table.rows[0] == [
        "RK-20260617-001",
        "待验收",
        "常规入库",
        "CG-20260617-001",
        "2026-06-17 14:00:00",
    ]
    assert "按状态筛选" in resp.data.summary


@pytest.mark.asyncio
async def test_inbound_list_empty():
    handler = InboundListFTHandler()
    mock = MockFrManageClient(
        {"code": 200, "message": "操作成功", "data": {"total": 0, "list": []}}
    )
    resp = await handler.execute({}, client=mock)
    assert resp.code == 0
    assert "未查询到" in resp.data.summary
