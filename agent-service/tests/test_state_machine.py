"""状态机单元测试。"""

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from core.intent_recognizer import IntentRecognizer, IntentResult
from core.response import AgentResponse, AgentData, TableData
from core.state_machine import StateMachineEngine


class MockRecognizer(IntentRecognizer):
    """固定返回意图的识别器。"""

    def __init__(self, result: IntentResult) -> None:
        self._result = result

    async def recognize(
        self,
        user_input: str,
        *,
        session_id: str | None = None,
        mcp=None,
    ) -> IntentResult:
        _ = user_input, session_id, mcp
        return self._result


@pytest.mark.asyncio
async def test_build_task_list_stock_query():
    engine = StateMachineEngine(
        recognizer=MockRecognizer(
            IntentResult(intent="stock_query", confidence=0.9, entities={"productName": "洗发水"})
        )
    )
    tasks = engine.build_task_list(
        IntentResult(intent="stock_query", entities={"productName": "洗发水"})
    )
    assert len(tasks) == 1
    assert tasks[0].tool_id == "ft_query_inventory_list"
    assert tasks[0].params["productName"] == "洗发水"
    assert tasks[0].params["pageNum"] == 1


@pytest.mark.asyncio
async def test_run_unknown_intent():
    engine = StateMachineEngine(recognizer=MockRecognizer(IntentResult(intent="unknown")))
    resp = await engine.run("随便说说", session_id="sess_x")
    assert resp.code == 40001


@pytest.mark.asyncio
async def test_run_skill_inventory_health():
    engine = StateMachineEngine(
        recognizer=MockRecognizer(
            IntentResult(intent="inventory_health_query", confidence=0.9)
        )
    )
    mock_skill_response = AgentResponse.success(
        summary="库存健康分析：共 3 个商品",
        raw={"stats": {"total": 3}},
    )
    mcp = MagicMock()
    mcp.session_exists = AsyncMock(return_value=True)
    mcp.append_result = AsyncMock()
    mcp.append_dialogue_turn = AsyncMock()
    skill_mock = MagicMock()
    skill_mock.execute = AsyncMock(return_value=mock_skill_response)

    with patch.dict(
        "core.state_machine.SKILL_REGISTRY",
        {"skill_inventory_health": skill_mock},
        clear=False,
    ):
        resp = await engine.run("库存健康吗", session_id="sess_skill", mcp=mcp)

    assert resp.code == 0
    assert "库存健康" in resp.data.summary
    skill_mock.execute.assert_awaited_once()
    mcp.append_result.assert_awaited()


@pytest.mark.asyncio
async def test_run_executes_ft_and_returns():
    recognizer = MockRecognizer(
        IntentResult(intent="product_query", confidence=0.95, entities={"pageNum": 1, "pageSize": 5})
    )
    engine = StateMachineEngine(recognizer=recognizer)
    mock_response = AgentResponse.success(
        summary="共 0 条商品",
        table=TableData(headers=["名称"], rows=[]),
        raw={"total": 0},
    )

    with patch("core.state_machine.execute_ft", new_callable=AsyncMock) as mock_exec:
        mock_exec.return_value = mock_response
        with patch.object(engine, "_record_dialogue_turn", new_callable=AsyncMock):
            resp = await engine.run("查商品列表", session_id="sess_1", mcp=None)

    assert resp.code == 0
    assert resp.data.summary == "共 0 条商品"
    assert resp.data.raw["intent"] == "product_query"
    mock_exec.assert_awaited_once_with(
        "ft_query_product",
        {"pageNum": 1, "pageSize": 5},
        trace_id=None,
    )


@pytest.mark.asyncio
async def test_run_ft_failure_writes_mcp_and_friendly_msg():
    recognizer = MockRecognizer(
        IntentResult(intent="product_query", confidence=0.9, entities={})
    )
    engine = StateMachineEngine(recognizer=recognizer)
    fail_response = AgentResponse.failure(msg="查询超时，请稍后重试", code=504)

    mcp = MagicMock()
    mcp.session_exists = AsyncMock(return_value=True)
    mcp.append_result = AsyncMock()

    with patch("core.state_machine.execute_ft", new_callable=AsyncMock) as mock_exec:
        mock_exec.return_value = fail_response
        with patch.object(engine, "_record_dialogue_turn", new_callable=AsyncMock):
            resp = await engine.run("查商品", session_id="sess_fail", mcp=mcp)

    assert resp.code == 504
    assert "商品" in resp.msg
    assert "超时" in resp.msg
    assert resp.data.raw["failed_tool_id"] == "ft_query_product"
    mcp.append_result.assert_awaited_once()
    payload = mcp.append_result.await_args.args[2]
    assert payload["ok"] is False

