"""
FastAPI 应用工厂。
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI

from api.middlewares.trace import TraceMiddleware
from api.routes import chat, health, mcp, tools
from core.config import get_settings
from core.logging_config import setup_logging
from mcp.context_manager import get_mcp_manager

load_dotenv()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    应用生命周期：启动时连接 Redis，关闭时释放资源。
    """
    setup_logging()
    mcp = get_mcp_manager()
    await mcp.connect()
    app.state.mcp = mcp
    yield
    await mcp.close()


def create_app() -> FastAPI:
    """
    创建并配置 FastAPI 应用实例。
    """
    settings = get_settings()
    app = FastAPI(
        title=settings.app.name,
        version=settings.app.version,
        description="酒店进销存 AI 查询 agent-service",
        lifespan=lifespan,
    )
    app.add_middleware(TraceMiddleware)
    app.include_router(health.router)
    app.include_router(chat.router)
    app.include_router(mcp.router)
    app.include_router(tools.router)
    return app


app = create_app()
