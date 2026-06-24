"""skill_monthly_summary 单元测试。"""

from unittest.mock import patch

import pytest

from tools.skills.monthly_summary import MonthlySummarySkill


@pytest.mark.asyncio
async def test_monthly_summary_aggregate():
    skill = MonthlySummarySkill()
    records = [
        {
            "productName": "牙具",
            "category": "客房用品",
            "changeType": 1,
            "changeQuantity": 100,
            "createTime": "2026-01-15 10:00:00",
        },
        {
            "productName": "牙具",
            "category": "客房用品",
            "changeType": 2,
            "changeQuantity": 30,
            "createTime": "2026-01-20 11:00:00",
        },
        {
            "productName": "垃圾袋",
            "changeType": 1,
            "changeQuantity": 50,
            "createTime": "2026-02-01 09:00:00",
        },
    ]

    with patch(
        "tools.skills.monthly_summary.fetch_paginated_list",
        return_value=(None, records),
    ):
        resp = await skill.execute(
            "sess_1",
            {"startTime": "2026-01-01T00:00:00", "endTime": "2026-02-28T23:59:59"},
        )

    assert resp.code == 0
    rows = resp.data.table.rows
    assert len(rows) >= 2
    jan = next(r for r in rows if r[0] == "2026-01")
    assert jan[1] == 100
    assert jan[2] == 30
    assert jan[3] == 70
