"""意图识别器测试（Mock LLM）。"""

from unittest.mock import AsyncMock, MagicMock

import pytest

from core.intent_recognizer import IntentRecognizer


@pytest.mark.asyncio
async def test_recognize_stock_query():
    llm = MagicMock()
    llm.chat_completion = AsyncMock(
        return_value='{"intent": "stock_query", "confidence": 0.92, "params": {"productName": "毛巾"}}'
    )
    recognizer = IntentRecognizer(llm=llm)
    result = await recognizer.recognize("查一下毛巾库存")
    assert result.intent == "stock_query"
    assert result.entities.get("productName") == "毛巾"


@pytest.mark.asyncio
async def test_recognize_invalid_intent_becomes_unknown():
    llm = MagicMock()
    llm.chat_completion = AsyncMock(
        return_value='{"intent": "not_a_real_intent", "confidence": 0.5, "params": {}}'
    )
    recognizer = IntentRecognizer(llm=llm)
    result = await recognizer.recognize("hello")
    assert result.intent == "unknown"


@pytest.mark.asyncio
async def test_recognize_llm_failure():
    llm = MagicMock()
    llm.chat_completion = AsyncMock(side_effect=RuntimeError("api down"))
    recognizer = IntentRecognizer(llm=llm)
    result = await recognizer.recognize("查库存")
    assert result.intent == "unknown"
