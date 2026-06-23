"""ft_query_receive_list 单元测试。"""

import pytest

from clients.fr_manage import FrManageClient
from tools.ft.receive_list import ReceiveListFTHandler


class MockFrManageClient(FrManageClient):
    def __init__(self, response: dict):
        self._response = response

    async def get(self, path: str, params=None):
        assert path == "/receive/list"
        return self._response

    def clamp_page_size(self, params):
        return dict(params)


@pytest.mark.asyncio
async def test_receive_list_success():
    handler = ReceiveListFTHandler()
    mock = MockFrManageClient(
        {
            "code": 200,
            "message": "操作成功",
            "data": {
                "total": 1,
                "list": [
                    {
                        "receiveNo": "LY-20260617-001",
                        "statusName": "待出库",
                        "deptName": "客房部",
                        "applyUserRealName": "测试员工",
                        "applyTime": "2026-06-17 09:00:00",
                    }
                ],
            },
        }
    )
    resp = await handler.execute({"status": 2}, client=mock)
    assert resp.code == 0
    assert resp.data.table.rows[0][0] == "LY-20260617-001"
    assert resp.data.table.rows[0][1] == "待出库"
