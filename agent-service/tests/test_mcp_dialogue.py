"""MCP 对话历史与 Few-shot 按需加载测试。"""

import pytest

from core.intent_recognizer import IntentRecognizer
from core.mcp_dialogue import build_turn_summary, format_dialogue_history
from core.response import AgentResponse, AgentData
from mcp.context_manager import MCPContextManager


class FakeRedis:
    def __init__(self):
        self._store: dict[str, str] = {}

    async def exists(self, key: str):
        return key in self._store

    async def get(self, key: str):
        return self._store.get(key)

    async def setex(self, key: str, ttl: int, value: str):
        _ = ttl
        self._store[key] = value


@pytest.fixture
def mcp_manager():
    manager = MCPContextManager()
    manager._redis = FakeRedis()
    return manager


def test_format_dialogue_history():
    dialogue = [
        {"user": "查库存", "intent": "stock_query", "summary": "共 8 条", "ok": True},
        {"user": "那采购呢", "intent": "purchase_query", "summary": "共 3 条", "ok": True},
    ]
    text = format_dialogue_history(dialogue)
    assert "查库存" in text
    assert "那采购呢" in text


@pytest.mark.asyncio
async def test_few_shot_loaded_only_once(mcp_manager):
    session_id = await mcp_manager.create_session()
    llm = __import__("unittest.mock").mock.AsyncMock()
    llm.chat_completion = __import__("unittest.mock").mock.AsyncMock(
        return_value='{"intent": "stock_query", "confidence": 0.9, "params": {}}'
    )
    recognizer = IntentRecognizer(llm=llm)

    await recognizer.recognize("查库存", session_id=session_id, mcp=mcp_manager)
    first_prompt = llm.chat_completion.await_args_list[0][0][0][0]["content"]
    assert "Few-shot" in first_prompt

    await recognizer.recognize("那采购呢", session_id=session_id, mcp=mcp_manager)
    second_prompt = llm.chat_completion.await_args_list[1][0][0][0]["content"]
    assert "已在首轮注入" in second_prompt
    assert "Few-shot 参考示例" not in second_prompt

    ctx = await mcp_manager.get_context(session_id)
    assert ctx["few_shot_loaded"] is True


@pytest.mark.asyncio
async def test_dialogue_history_in_second_prompt(mcp_manager):
    session_id = await mcp_manager.create_session()
    await mcp_manager.append_dialogue_turn(
        session_id,
        {"user": "查库存", "intent": "stock_query", "summary": "共 8 条", "ok": True},
    )
    await mcp_manager.mark_few_shot_loaded(session_id)

    llm = __import__("unittest.mock").mock.AsyncMock()
    llm.chat_completion = __import__("unittest.mock").mock.AsyncMock(
        return_value='{"intent": "purchase_query", "confidence": 0.9, "params": {}}'
    )
    recognizer = IntentRecognizer(llm=llm)
    await recognizer.recognize("那采购呢", session_id=session_id, mcp=mcp_manager)

    prompt = llm.chat_completion.await_args_list[0][0][0][0]["content"]
    assert "查库存" in prompt
    assert "共 8 条" in prompt


def test_build_turn_summary():
    resp = AgentResponse.success(summary="共 5 条商品")
    class FakeIntent:
        intent = "product_query"
    text = build_turn_summary(resp, FakeIntent())
    assert "product_query" in text
    assert "共 5 条" in text
