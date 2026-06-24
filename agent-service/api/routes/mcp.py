"""
MCP 会话与上下文 HTTP 路由。
"""

from __future__ import annotations

from fastapi import APIRouter, Request

from core.response import AgentResponse

router = APIRouter(prefix="/api/mcp", tags=["mcp"])


def _get_mcp(request: Request):
    """从 app.state 获取 MCP 管理器。"""
    return request.app.state.mcp


@router.post("/session")
async def create_session(request: Request) -> AgentResponse:
    """
    创建 MCP 会话，返回 session_id。

    后续 FT 调用可传 sessionId Query 将结果写入该会话。
    """
    mcp = _get_mcp(request)
    session_id = await mcp.create_session()
    return AgentResponse.success(
        summary="MCP 会话已创建",
        raw={"session_id": session_id},
    )


@router.get("/session/{session_id}/context")
async def get_session_context(session_id: str, request: Request) -> AgentResponse:
    """
    读取指定会话的完整上下文（含 steps 列表）。
    """
    mcp = _get_mcp(request)
    if not await mcp.session_exists(session_id):
        return AgentResponse.failure(msg=f"MCP 会话不存在: {session_id}", code=40404)
    context = await mcp.get_context(session_id)
    step_count = len(context.get("steps", []))
    return AgentResponse.success(
        summary=f"会话 {session_id} 共 {step_count} 步执行记录",
        raw=context,
    )


@router.get("/rules")
async def get_rules(request: Request) -> AgentResponse:
    """
    返回进程内加载的防幻觉规则（rules.yaml，只读）。
    """
    mcp = _get_mcp(request)
    rules = mcp.get_rules()
    return AgentResponse.success(
        summary="已加载 MCP 规则",
        raw=rules,
    )
