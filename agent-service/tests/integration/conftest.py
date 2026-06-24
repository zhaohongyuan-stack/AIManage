"""
集成测试公共 fixture。

默认跳过；设置 RUN_INTEGRATION=1 且 agent/FrManage 已启动后执行。
"""

from __future__ import annotations

import os

import httpx
import pytest

AGENT_BASE_URL = os.getenv("AGENT_BASE_URL", "http://localhost:8000")
FR_API_BASE_URL = os.getenv("FR_API_BASE_URL", "http://localhost:8080/api/v1")


@pytest.fixture(scope="session")
def integration_enabled() -> None:
    """
    集成测试总开关。

    RUN_INTEGRATION 未设为 1 时跳过全部集成用例。
    """
    if os.getenv("RUN_INTEGRATION") != "1":
        pytest.skip("集成测试已跳过：设置 RUN_INTEGRATION=1 并启动 agent + FrManage")


@pytest.fixture
async def live_agent(integration_enabled):
    """
    连接运行中的 agent-service HTTP 客户端。
    """
    async with httpx.AsyncClient(base_url=AGENT_BASE_URL, timeout=30.0) as client:
        yield client


@pytest.fixture
async def live_fr_manage(integration_enabled):
    """
    连接运行中的 FrManage HTTP 客户端。
    """
    async with httpx.AsyncClient(base_url=FR_API_BASE_URL, timeout=15.0) as client:
        yield client


@pytest.fixture
async def require_healthy_stack(live_agent):
    """
    要求 /health 三项均为 ok，否则跳过当前用例。
    """
    resp = await live_agent.get("/health")
    if resp.status_code != 200:
        pytest.skip(f"agent /health 非 200: {resp.status_code}")
    body = resp.json()
    if body.get("status") != "ok":
        checks = body.get("checks", {})
        pytest.skip(f"环境未就绪 status={body.get('status')} checks={checks}")
    return body
