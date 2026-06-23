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
async def test_all_ft_implemented(client):
    resp = await client.get("/api/tools")
    body = resp.json()
    implemented = body["data"]["raw"]["implemented_ft"]
    assert len(implemented) == 12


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


@pytest.mark.asyncio
async def test_invoke_inbound_list_ft(client):
    mock_response = {
        "code": 200,
        "message": "操作成功",
        "data": {
            "total": 1,
            "list": [
                {
                    "inboundNo": "RK-20260617-001",
                    "statusName": "已验收",
                    "inboundTypeName": "常规入库",
                    "purchaseNo": "CG-20260617-001",
                    "createTime": "2026-06-17 15:00:00",
                }
            ],
        },
    }
    with patch("tools.ft.base.FrManageClient") as mock_cls:
        instance = mock_cls.return_value
        instance.get = AsyncMock(return_value=mock_response)
        instance.clamp_page_size = lambda p: p

        resp = await client.get(
            "/api/tools/ft_query_inbound_list",
            params={"pageNum": 1, "purchaseNo": "CG-2026"},
        )

    assert resp.status_code == 200
    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["table"]["rows"][0][0] == "RK-20260617-001"
    assert body["data"]["table"]["rows"][0][1] == "已验收"


@pytest.mark.asyncio
async def test_invoke_inbound_detail_ft(client):
    mock_response = {
        "code": 200,
        "message": "操作成功",
        "data": {
            "inboundNo": "RK-20260617-001",
            "items": [
                {
                    "productName": "瓶装洗发水",
                    "actualQuantity": 50,
                    "batchNo": "B01",
                    "expiryDate": "2027-06-01",
                }
            ],
        },
    }
    with patch("tools.ft.base.FrManageClient") as mock_cls:
        instance = mock_cls.return_value
        instance.get = AsyncMock(return_value=mock_response)
        resp = await client.get("/api/tools/ft_query_inbound_detail", params={"inboundId": 301})

    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["table"]["rows"][0][2] == 50


@pytest.mark.asyncio
async def test_invoke_receive_list_ft(client):
    mock_response = {
        "code": 200,
        "message": "操作成功",
        "data": {
            "total": 1,
            "list": [
                {
                    "receiveNo": "LY-20260617-001",
                    "statusName": "已出库",
                    "deptName": "客房部",
                    "applyUserRealName": "张三",
                    "applyTime": "2026-06-17 10:00:00",
                }
            ],
        },
    }
    with patch("tools.ft.base.FrManageClient") as mock_cls:
        instance = mock_cls.return_value
        instance.get = AsyncMock(return_value=mock_response)
        instance.clamp_page_size = lambda p: p
        resp = await client.get("/api/tools/ft_query_receive_list", params={"pageNum": 1})

    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["table"]["rows"][0][1] == "已出库"


@pytest.mark.asyncio
async def test_invoke_receive_detail_ft(client):
    mock_response = {
        "code": 200,
        "message": "操作成功",
        "data": {
            "receiveNo": "LY-20260617-001",
            "items": [{"productName": "牙具", "quantity": 10, "unitPrice": 2.2, "amount": 22.0}],
        },
    }
    with patch("tools.ft.base.FrManageClient") as mock_cls:
        instance = mock_cls.return_value
        instance.get = AsyncMock(return_value=mock_response)
        resp = await client.get("/api/tools/ft_query_receive_detail", params={"receiveId": 201})

    body = resp.json()
    assert body["code"] == 0
    assert body["data"]["table"]["rows"][0][1] == "牙具"


@pytest.mark.asyncio
async def test_invoke_inventory_warning_ft(client):
    mock_response = {
        "code": 200,
        "message": "操作成功",
        "data": {
            "total": 1,
            "list": [{"productName": "洗发水", "stockQuantity": 10, "warningThreshold": 30, "suggestPurchase": 50}],
        },
    }
    with patch("tools.ft.base.FrManageClient") as mock_cls:
        instance = mock_cls.return_value
        instance.get = AsyncMock(return_value=mock_response)
        instance.clamp_page_size = lambda p: p
        resp = await client.get("/api/tools/ft_query_inventory_warning", params={"pageNum": 1})
    assert resp.json()["code"] == 0


@pytest.mark.asyncio
async def test_invoke_inventory_record_ft(client):
    mock_response = {
        "code": 200,
        "message": "操作成功",
        "data": {
            "total": 1,
            "list": [
                {
                    "productName": "牙具",
                    "changeTypeName": "正常出库",
                    "changeQuantity": -10,
                    "afterQuantity": 90,
                    "relatedNo": "LY-001",
                    "createTime": "2026-06-17 11:00:00",
                }
            ],
        },
    }
    with patch("tools.ft.base.FrManageClient") as mock_cls:
        instance = mock_cls.return_value
        instance.get = AsyncMock(return_value=mock_response)
        instance.clamp_page_size = lambda p: p
        resp = await client.get("/api/tools/ft_query_inventory_record", params={"pageNum": 1})
    assert resp.json()["data"]["table"]["rows"][0][1] == "正常出库"


@pytest.mark.asyncio
async def test_invoke_supplier_ft(client):
    mock_response = {
        "code": 200,
        "message": "操作成功",
        "data": {
            "total": 1,
            "list": [{"supplierName": "测试供应商", "contactPerson": "李", "contactPhone": "139", "address": "大连"}],
        },
    }
    with patch("tools.ft.base.FrManageClient") as mock_cls:
        instance = mock_cls.return_value
        instance.get = AsyncMock(return_value=mock_response)
        instance.clamp_page_size = lambda p: p
        resp = await client.get("/api/tools/ft_query_supplier", params={"pageNum": 1})
    assert resp.json()["data"]["table"]["rows"][0][0] == "测试供应商"
