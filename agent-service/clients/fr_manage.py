"""
FrManage HTTP 客户端。

封装对 Spring Boot 后端的 GET 请求，Demo 阶段无 JWT。
"""

from __future__ import annotations

import logging
from typing import Any

import httpx

from core.config import Settings, get_settings

logger = logging.getLogger(__name__)


class FrManageClient:
    """
    FrManage REST API 异步客户端。
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._base_url = self._settings.fr_manage.base_url.rstrip("/")
        self._timeout = self._settings.fr_manage.timeout

    async def ping(self) -> bool:
        """
        探测 FrManage 是否可达（尝试字典接口）。
        """
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                resp = await client.get(f"{self._base_url}/dict/categories")
                return resp.status_code == 200
        except httpx.HTTPError:
            return False

    async def get(
        self,
        path: str,
        params: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """
        发起 GET 请求并返回 JSON 字典。

        @param path 相对路径，如 /inventory/list
        @param params Query 参数
        @raises httpx.HTTPError 网络或超时异常
        """
        url = f"{self._base_url}{path}"
        query = {k: v for k, v in (params or {}).items() if v is not None}

        async with httpx.AsyncClient(timeout=float(self._timeout)) as client:
            response = await client.get(url, params=query)
            try:
                data = response.json()
            except Exception:
                data = {}

            if response.status_code >= 400:
                logger.warning(
                    "FrManage GET %s HTTP %s body=%s",
                    path,
                    response.status_code,
                    data,
                )
                if isinstance(data, dict) and data.get("code") is not None:
                    return data
                response.raise_for_status()

            logger.debug("FrManage GET %s params=%s code=%s", path, query, data.get("code"))
            return data

    def inject_operator_user_id(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        为需要 operatorUserId 的接口注入配置的 admin 用户 ID。
        """
        if "operatorUserId" not in params or params.get("operatorUserId") is None:
            params = dict(params)
            params["operatorUserId"] = self._settings.fr_manage.operator_user_id
        return params

    def clamp_page_size(self, params: dict[str, Any]) -> dict[str, Any]:
        """
        将 pageSize 限制在配置的 max_page_size 以内。
        """
        max_size = self._settings.limits.max_page_size
        params = dict(params)
        page_size = int(params.get("pageSize", 10))
        params["pageSize"] = min(page_size, max_size)
        return params
