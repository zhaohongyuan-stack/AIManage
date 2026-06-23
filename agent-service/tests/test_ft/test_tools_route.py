"""FT 路由集成测试（Mock FrManage）。"""

from unittest.mock import AsyncMock, patch

import pytest


@pytest.mark.asyncio
async def test_invoke_inventory_list_ft(client):
    mock_response = {
        "code": 200,
        "message": "操作成功",
        "data": {
            "total": 1,
            "list": [
                {
                    "productName": "一次性牙具套装",
                    "category": "客房用品",
                    "stockQuantity": 48,
                    "unit": "套",
                    "unitCost": 2.2,
                    "totalCost": 105.6,
                }
            ],
        },
    }
    with patch("tools.ft.base.FrManageClient") as mock_cls:
        instance = mock_cls.return_value
        instance.get = AsyncMock(return_value=mock_response)

        resp = await client.get("/api/tools/ft_query_inventory_list", params={"productName": "牙具"})

    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["table"]["rows"][0][0] == "一次性牙具套装"


@pytest.mark.asyncio
async def test_invoke_department_tree_ft(client):
    mock_response = {
        "code": 200,
        "message": "操作成功",
        "data": [
            {
                "id": 1,
                "deptName": "客房部",
                "parentId": 0,
                "children": [{"id": 2, "deptName": "子部门", "parentId": 1, "children": []}],
            }
        ],
    }
    with patch("tools.ft.base.FrManageClient") as mock_cls:
        instance = mock_cls.return_value
        instance.get = AsyncMock(return_value=mock_response)

        resp = await client.get("/api/tools/ft_query_department")

    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["table"]["rows"] == [[1, "客房部", 0]]
    assert body["data"]["raw"][0]["children"][0]["deptName"] == "子部门"


@pytest.mark.asyncio
async def test_invoke_product_list_ft(client):
    mock_response = {
        "code": 200,
        "message": "操作成功",
        "data": {
            "total": 1,
            "list": [
                {
                    "productName": "瓶装洗发水",
                    "category": "客房用品",
                    "spec": "300ml/瓶",
                    "unit": "瓶",
                }
            ],
        },
    }
    with patch("tools.ft.base.FrManageClient") as mock_cls:
        instance = mock_cls.return_value
        instance.get = AsyncMock(return_value=mock_response)
        instance.clamp_page_size = lambda p: p

        resp = await client.get(
            "/api/tools/ft_query_product",
            params={"productName": "洗发水"},
        )

    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["table"]["rows"][0][0] == "瓶装洗发水"


@pytest.mark.asyncio
async def test_invoke_unimplemented_ft(client):
    resp = await client.get("/api/tools/ft_query_inbound_list")
    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 501


@pytest.mark.asyncio
async def test_invoke_purchase_list_ft(client):
    mock_response = {
        "code": 200,
        "message": "操作成功",
        "data": {
            "total": 1,
            "list": [
                {
                    "purchaseNo": "CG-20260617-001",
                    "statusName": "已通过",
                    "deptName": "客房部",
                    "supplierName": "测试供应商",
                    "applyTime": "2026-06-17 09:00:00",
                }
            ],
        },
    }
    with patch("tools.ft.base.FrManageClient") as mock_cls:
        instance = mock_cls.return_value
        instance.get = AsyncMock(return_value=mock_response)
        instance.clamp_page_size = lambda p: p
        instance.inject_operator_user_id = lambda p: {**p, "operatorUserId": 1}

        resp = await client.get("/api/tools/ft_query_purchase_list", params={"pageNum": 1})

    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["table"]["rows"][0][1] == "已通过"


@pytest.mark.asyncio
async def test_invoke_purchase_detail_ft(client):
    mock_response = {
        "code": 200,
        "message": "操作成功",
        "data": {
            "purchaseNo": "CG-20260617-001",
            "items": [
                {
                    "productName": "一次性牙具套装",
                    "quantity": 10,
                    "unitPrice": 2.2,
                    "amount": 22.0,
                }
            ],
        },
    }
    with patch("tools.ft.base.FrManageClient") as mock_cls:
        instance = mock_cls.return_value
        instance.get = AsyncMock(return_value=mock_response)

        resp = await client.get(
            "/api/tools/ft_query_purchase_detail",
            params={"purchaseId": 101},
        )

    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["table"]["rows"][0][0] == "CG-20260617-001"
    assert body["data"]["table"]["rows"][0][1] == "一次性牙具套装"
