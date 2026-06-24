"""状态机单元测试。"""

from unittest.mock import AsyncMock, patch

import pytest

from core.intent_recognizer import IntentRecognizer, IntentResult
from core.response import AgentResponse, AgentData, TableData
from core.state_machine import StateMachineEngine


class MockRecognizer(IntentRecognizer):
    """固定返回意图的识别器。"""

    def __init__(self, result: IntentResult) -> None:
        self._result = result

    async def recognize(self, user_input: str) -> IntentResult:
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
async def test_run_skill_placeholder():
    engine = StateMachineEngine(
        recognizer=MockRecognizer(IntentResult(intent="dept_consumption_query", confidence=0.8))
    )
    resp = await engine.run("客房部6月消耗", session_id="sess_x")
    assert resp.code == 501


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
        resp = await engine.run("查商品列表", session_id="sess_1", mcp=None)

    assert resp.code == 0
    assert resp.data.summary == "共 0 条商品"
    assert resp.data.raw["intent"] == "product_query"
    mock_exec.assert_awaited_once_with(
        "ft_query_product",
        {"pageNum": 1, "pageSize": 5},
        trace_id=None,
    )
