"""ft_query_department 单元测试。"""

import pytest

from clients.fr_manage import FrManageClient
from tools.ft.department_tree import DepartmentTreeFTHandler


class MockFrManageClient(FrManageClient):
    def __init__(self, response: dict):
        self._response = response

    async def get(self, path: str, params=None):
        assert path == "/department/tree"
        assert params == {}
        return self._response


@pytest.mark.asyncio
async def test_department_tree_success():
    handler = DepartmentTreeFTHandler()
    mock = MockFrManageClient(
        {
            "code": 200,
            "message": "操作成功",
            "data": [
                {
                    "id": 1,
                    "deptName": "客房部",
                    "parentId": 0,
                    "children": [
                        {
                            "id": 2,
                            "deptName": "楼层组",
                            "parentId": 1,
                            "children": [],
                        }
                    ],
                },
                {
                    "id": 3,
                    "deptName": "餐饮部",
                    "parentId": 0,
                    "children": [],
                },
            ],
        }
    )
    resp = await handler.execute({}, client=mock)
    assert resp.code == 0
    assert len(resp.data.table.rows) == 2
    assert resp.data.table.rows[0] == [1, "客房部", 0]
    assert resp.data.table.rows[1] == [3, "餐饮部", 0]
    assert len(resp.data.raw) == 2
    assert resp.data.raw[0]["children"][0]["deptName"] == "楼层组"
    assert "2 个一级部门" in resp.data.summary


@pytest.mark.asyncio
async def test_department_tree_empty():
    handler = DepartmentTreeFTHandler()
    mock = MockFrManageClient({"code": 200, "message": "操作成功", "data": []})
    resp = await handler.execute({}, client=mock)
    assert resp.code == 0
    assert "未查询到" in resp.data.summary
    assert resp.data.table.rows == []
