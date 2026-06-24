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
        AgentResponse.failure(
            msg="[网络连接失败] 无法连接 FrManage（连接被拒绝或主机不可达）",
            code=50001,
        ),
    )
    assert "商品" in msg
    assert "FrManage" in msg or "进销存" in msg


def test_friendly_database_error():
    msg = friendly_ft_failure_message(
        "ft_query_inventory_warning",
        AgentResponse.failure(
            msg="[数据库错误] 数据库操作失败（FrManage code=50302）",
            code=50302,
        ),
    )
    assert "数据库" in msg
    assert "50302" not in msg or "数据库操作失败" in msg
