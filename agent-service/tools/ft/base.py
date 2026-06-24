"""
Function Tool 执行器基类。

封装：参数规范化 → 调用 FrManage → 转换为 agent 响应。
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import Any

import httpx

from clients.fr_manage import FrManageClient
from core.config import Settings, get_settings
from core.logging_config import log_event
from core.response import AgentResponse
from core.tool_registry import ToolDefinition

logger = logging.getLogger(__name__)


class BaseFTHandler(ABC):
    """
    FT 处理器抽象基类，子类实现 api_path 与 build_response。
    """

    tool_id: str = ""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()

    @property
    @abstractmethod
    def api_path(self) -> str:
        """FrManage 相对路径，如 /inventory/list。"""

    def normalize_params(self, params: dict[str, Any], client: FrManageClient) -> dict[str, Any]:
        """
        规范化 Query 参数：默认值、pageSize 上限、operatorUserId 注入等。
        子类可覆盖以追加规则。
        """
        normalized = {k: v for k, v in params.items() if v is not None and v != ""}
        normalized.setdefault("pageNum", 1)
        normalized.setdefault("pageSize", 10)
        return client.clamp_page_size(normalized)

    @abstractmethod
    def build_response(self, fr_result: dict[str, Any], params: dict[str, Any]) -> AgentResponse:
        """
        将 FrManage 成功响应转为 AgentResponse（含 summary / table）。
        """

    async def execute(
        self,
        params: dict[str, Any],
        client: FrManageClient | None = None,
        trace_id: str | None = None,
    ) -> AgentResponse:
        """
        执行单次 FT 调用（Phase 1：仅单页，不自动翻页）。
        """
        fr_client = client or FrManageClient(self._settings)
        query = self.normalize_params(params, fr_client)
        trace = trace_id or "-"

        log_event(
            logger,
            "tool_execution_start",
            trace_id=trace,
            tool_id=self.tool_id,
            params=query,
        )

        try:
            fr_result = await fr_client.get(self.api_path, query)
        except httpx.TimeoutException:
            log_event(logger, "tool_execution_failed", trace_id=trace, tool_id=self.tool_id, reason="timeout")
            return AgentResponse.failure(msg="查询超时，请稍后重试", code=504)
        except httpx.ConnectError as exc:
            log_event(
                logger,
                "tool_execution_failed",
                trace_id=trace,
                tool_id=self.tool_id,
                reason=f"connect:{exc}",
            )
            return AgentResponse.failure(
                msg="[网络连接失败] 无法连接 FrManage（连接被拒绝或主机不可达，非数据库/业务错误）",
                code=50001,
            )
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            log_event(
                logger,
                "tool_execution_failed",
                trace_id=trace,
                tool_id=self.tool_id,
                reason=f"http_status:{status}",
            )
            return AgentResponse.failure(
                msg=f"[HTTP 异常] FrManage 返回 HTTP {status}，且无 JSON 业务错误体，请查后端日志",
                code=50003,
            )
        except httpx.HTTPError as exc:
            log_event(logger, "tool_execution_failed", trace_id=trace, tool_id=self.tool_id, reason=str(exc))
            return AgentResponse.failure(
                msg=f"[网络异常] FrManage 请求失败：{exc}",
                code=50001,
            )

        response = self.build_response(fr_result, query)
        log_event(
            logger,
            "tool_execution",
            trace_id=trace,
            tool_id=self.tool_id,
            code=response.code,
        )
        return response


def resolve_api_path(tool: ToolDefinition, fallback: str) -> str:
    """
    从工具注册表读取 api.path，缺省用子类 fallback。
    """
    api = tool.full_definition.get("api", {})
    return api.get("path", fallback)
