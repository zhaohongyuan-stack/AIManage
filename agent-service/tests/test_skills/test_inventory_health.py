"""skill_inventory_health 单元测试。"""

from unittest.mock import AsyncMock, patch

import pytest

from tools.skills.inventory_health import InventoryHealthSkill


@pytest.mark.asyncio
async def test_inventory_health_classify():
    skill = InventoryHealthSkill()
    inventory = [
        {
            "productId": 1,
            "productName": "A",
            "category": "客房",
            "stockQuantity": 5,
            "warningThreshold": 10,
        },
        {
            "productId": 2,
            "productName": "B",
            "category": "食材",
            "stockQuantity": 100,
            "warningThreshold": 10,
        },
    ]
    warning = [
        {"productId": 1, "productName": "A", "stockQuantity": 5, "warningThreshold": 10},
    ]

    async def fake_fetch(ft_id, base_params=None, **kwargs):
        if ft_id == "ft_query_inventory_list":
            return None, inventory
        if ft_id == "ft_query_inventory_warning":
            return None, warning
        return None, []

    with patch(
        "tools.skills.inventory_health.fetch_paginated_list",
        side_effect=fake_fetch,
    ):
        resp = await skill.execute("sess_1", {})

    assert resp.code == 0
    assert resp.data.raw["stats"]["warning"] == 1
    assert resp.data.raw["stats"]["backlog"] == 1
    assert resp.data.raw["stats"]["normal"] == 0
    assert "预警" in resp.data.summary
