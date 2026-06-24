"""FT 错误友好提示单元测试。"""

from core.ft_errors import friendly_ft_failure_message
from core.response import AgentResponse


def test_friendly_timeout():
    msg = friendly_ft_failure_message(
        "ft_query_inventory_list",
        AgentResponse.failure(msg="查询超时，请稍后重试", code=504),
    )
    assert "库存" in msg or "ft_query" not in msg
    assert "超时" in msg


def test_friendly_fr_manage_down():
    msg = friendly_ft_failure_message(
        "ft_query_product",
        AgentResponse.failure(msg="查询失败，FrManage 服务不可用", code=50001),
    )
    assert "商品" in msg
    assert "FrManage" in msg or "进销存" in msg
