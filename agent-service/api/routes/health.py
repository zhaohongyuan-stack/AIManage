"""
健康检查路由：Agent / Redis / FrManage 连通性。
"""

from __future__ import annotations

from fastapi import APIRouter, Request

from clients.fr_manage import FrManageClient
from core.config import get_settings
from core.response import AgentResponse

router = APIRouter(tags=["health"])


@router.get("/health")
async def health_check(request: Request) -> dict:
    """
    存活检查：返回各依赖连通状态。

    @returns overall 为 ok 当 agent 自身正常；degraded 表示 FrManage 或 Redis 不可用
    """
    settings = get_settings()
    mcp = request.app.state.mcp

    redis_ok = await mcp.ping()
    fr_ok = await FrManageClient(settings).ping()

    checks = {
        "agent": "ok",
        "redis": "ok" if redis_ok else "down",
        "fr_manage": "ok" if fr_ok else "down",
    }
    overall = "ok" if redis_ok and fr_ok else "degraded"

    return {
        "status": overall,
        "service": settings.app.name,
        "version": settings.app.version,
        "env": settings.env,
        "checks": checks,
    }


@router.get("/")
async def root() -> AgentResponse:
    """服务根路径说明。"""
    settings = get_settings()
    return AgentResponse.success(
        summary=f"{settings.app.name} v{settings.app.version} 运行中",
        raw={
            "docs": "/docs",
            "health": "/health",
            "tools": "/api/tools",
        },
    )
