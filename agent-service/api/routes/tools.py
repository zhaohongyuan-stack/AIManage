"""
FT / Skill HTTP 路由。
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, Field

from core.response import AgentResponse
from core.tool_registry import get_tool_registry
from tools.ft.executor import execute_ft, list_implemented_ft_ids
from tools.ft.mcp_hook import append_ft_result_to_mcp
from tools.skills.registry import SKILL_REGISTRY

router = APIRouter(prefix="/api/tools", tags=["tools"])


class SkillInvokeRequest(BaseModel):
    """Skill 调用请求体。"""

    session_id: str = Field(..., description="MCP 会话 ID")
    params: dict[str, Any] = Field(default_factory=dict)


@router.get("")
async def list_tools() -> AgentResponse:
    """
    列出已注册工具（轻量 short_description）。
    """
    registry = get_tool_registry()
    items = registry.list_short_descriptions()
    implemented = list_implemented_ft_ids()
    return AgentResponse.success(
        summary=f"已注册 {len(items)} 个工具，其中 FT 已实现 {len(implemented)} 个",
        raw={"tools": items, "implemented_ft": implemented},
    )


@router.get("/{ft_id}")
async def invoke_ft(
    request: Request,
    ft_id: str,
    pageNum: int | None = Query(None, ge=1, description="页码，从1开始"),
    pageSize: int | None = Query(None, ge=1, le=100, description="每页条数，最大100"),
    productName: str | None = Query(None, description="商品名称模糊匹配"),
    category: str | None = Query(None, description="商品分类精确匹配"),
    purchaseId: int | None = Query(None, description="采购单ID"),
    inboundId: int | None = Query(None, description="入库单ID"),
    receiveId: int | None = Query(None, description="领用单ID"),
    operatorUserId: int | None = Query(None, description="操作人ID（采购列表）"),
    status: int | None = Query(None, description="单据状态"),
    purchaseNo: str | None = Query(None, description="采购单号模糊匹配"),
    supplierName: str | None = Query(None, description="供应商名称"),
    deptId: int | None = Query(None, description="部门ID"),
    applyUserId: int | None = Query(None, description="申请人ID"),
    productId: int | None = Query(None, description="商品ID"),
    changeType: int | None = Query(None, description="库存变动类型"),
    startTime: str | None = Query(None, description="开始时间 ISO"),
    endTime: str | None = Query(None, description="结束时间 ISO"),
    inboundType: int | None = Query(None, description="入库类型"),
    sessionId: str | None = Query(None, description="MCP 会话ID，传入则将 FT 结果写入会话"),
) -> AgentResponse:
    """
    调用 Function Tool（GET + Query，与 FrManage 参数对齐）。

    各 FT 仅使用其所需的 Query 参数，其余忽略。
    """
    params = {
        k: v
        for k, v in {
            "pageNum": pageNum,
            "pageSize": pageSize,
            "productName": productName,
            "category": category,
            "purchaseId": purchaseId,
            "inboundId": inboundId,
            "receiveId": receiveId,
            "operatorUserId": operatorUserId,
            "status": status,
            "purchaseNo": purchaseNo,
            "supplierName": supplierName,
            "deptId": deptId,
            "applyUserId": applyUserId,
            "productId": productId,
            "changeType": changeType,
            "startTime": startTime,
            "endTime": endTime,
            "inboundType": inboundType,
        }.items()
        if v is not None
    }

    trace_id = getattr(request.state, "trace_id", None)
    response = await execute_ft(ft_id, params, trace_id=trace_id)
    await append_ft_result_to_mcp(request.app.state.mcp, sessionId, ft_id, response)
    return response


@router.post("/{skill_id}")
async def invoke_skill(skill_id: str, body: SkillInvokeRequest, request: Request) -> AgentResponse:
    """
    调用 Skill 多步编排。
    """
    registry = get_tool_registry()
    tool = registry.get(skill_id)
    if tool is None or tool.type != "skill":
        return AgentResponse.failure(msg=f"未找到 Skill: {skill_id}", code=404)

    skill = SKILL_REGISTRY.get(skill_id)
    if skill is None:
        return AgentResponse.failure(msg=f"Skill 未注册: {skill_id}", code=404)

    mcp = request.app.state.mcp
    trace_id = getattr(request.state, "trace_id", None)
    result = await skill.execute(
        body.session_id,
        body.params,
        mcp=mcp,
        trace_id=trace_id,
    )
    await append_ft_result_to_mcp(mcp, body.session_id, skill_id, result)
    return result
