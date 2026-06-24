"""FrManage 响应转换单元测试。"""

from core.fr_transform import empty_page_summary, fr_result_to_agent
from core.response import TableData


def test_fr_result_success():
    result = {
        "code": 200,
        "message": "操作成功",
        "data": {"total": 1, "list": [{"productName": "洗发水"}]},
    }
    resp = fr_result_to_agent(result, summary="共 1 条", table=TableData(headers=["名称"], rows=[["洗发水"]]))
    assert resp.code == 0
    assert resp.data.summary == "共 1 条"
    assert resp.data.table.rows[0][0] == "洗发水"


def test_fr_result_failure():
    result = {"code": 40001, "message": "参数错误", "data": None}
    resp = fr_result_to_agent(result)
    assert resp.code == 40001
    assert "[后端业务错误]" in resp.msg or "[业务" in resp.msg
    assert "参数错误" in resp.msg


def test_fr_result_database_failure():
    result = {"code": 50302, "message": "数据库操作失败", "data": None}
    resp = fr_result_to_agent(result)
    assert resp.code == 50302
    assert "[数据库错误]" in resp.msg
    assert "50302" in resp.msg


def test_empty_page_summary():
    assert "未查询到" in empty_page_summary(0, 1, "库存记录")
    assert "共 5 条" in empty_page_summary(5, 1, "库存记录")
