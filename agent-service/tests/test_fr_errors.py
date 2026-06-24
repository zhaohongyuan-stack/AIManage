"""FrManage 错误码分类单元测试。"""

from core.fr_errors import classify_fr_manage_code, format_fr_manage_failure, hint_for_fr_manage_code


def test_classify_database_error():
    info = classify_fr_manage_code(50302)
    assert info.category == "数据库错误"
    assert "SQL" in info.hint


def test_classify_redis_error():
    info = classify_fr_manage_code(50301)
    assert info.category == "Redis 不可用"


def test_classify_business_range():
    info = classify_fr_manage_code(41099)
    assert info.category == "业务校验失败"


def test_format_fr_manage_failure():
    code, msg = format_fr_manage_failure({"code": 50302, "message": "数据库操作失败"})
    assert code == 50302
    assert "[数据库错误]" in msg
    assert "50302" in msg
    assert "数据库操作失败" in msg


def test_hint_for_known_code():
    assert "Redis" in hint_for_fr_manage_code(50301)
