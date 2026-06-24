"""
对话 Chat HTTP 路由。

POST /api/chat：自然语言 → 意图识别 → 状态机执行 FT → 返回结构化结果。
"""

from __future__ import annotations

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from core.response import AgentResponse
from core.state_machine import StateMachineEngine

router = APIRouter(prefix="/api", tags=["chat"])


class ChatRequest(BaseModel):
    """对话请求体。"""

    message: str = Field(..., min_length=1, description="用户自然语言问题")
    sessionId: str | None = Field(None, description="MCP 会话 ID；不传则自动创建")


@router.post("/chat")
async def chat(request: Request, body: ChatRequest) -> AgentResponse:
    """
    自然语言查询入口。

    流程：DeepSeek 意图识别 → 状态机调度 FT → 可选写入 MCP 会话。
    """
    mcp = request.app.state.mcp
    session_id = body.sessionId
    if not session_id:
        session_id = await mcp.create_session()

    trace_id = getattr(request.state, "trace_id", None)
    engine = StateMachineEngine()
    response = await engine.run(
        body.message,
        session_id=session_id,
        mcp=mcp,
        trace_id=trace_id,
    )

    if response.data is not None and hasattr(response.data, "raw"):
        raw = response.data.raw
        if isinstance(raw, dict) and "session_id" not in raw:
            raw["session_id"] = session_id
    elif response.data is None and session_id:
        pass

    return response
