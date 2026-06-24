"""
MCP 上下文管理器（Phase 2 完善）。

使用 Redis 持久化会话级规则引用与步骤执行结果。
"""

from __future__ import annotations

import json
import logging
import uuid
from pathlib import Path
from typing import Any

import redis.asyncio as aioredis
import yaml

from core.config import Settings, get_settings

logger = logging.getLogger(__name__)

MCP_DIR = Path(__file__).resolve().parent


class MCPContextManager:
    """
    MCP 上下文：规则加载、会话创建、步骤结果追加。
    """

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings or get_settings()
        self._redis: aioredis.Redis | None = None
        self._rules = self._load_yaml(MCP_DIR / "rules.yaml")
        self._few_shot = self._load_yaml(MCP_DIR / "few_shot.yaml")

    @staticmethod
    def _load_yaml(path: Path) -> dict[str, Any]:
        if not path.exists():
            return {}
        with path.open(encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    async def connect(self) -> None:
        """建立 Redis 连接。"""
        self._redis = aioredis.from_url(
            self._settings.mcp.redis_url,
            decode_responses=True,
        )

    async def close(self) -> None:
        """关闭 Redis 连接。"""
        if self._redis is not None:
            await self._redis.aclose()
            self._redis = None

    async def ping(self) -> bool:
        """探测 Redis 是否可用。"""
        if self._redis is None:
            return False
        try:
            return bool(await self._redis.ping())
        except Exception:
            logger.exception("Redis ping failed")
            return False

    def get_rules(self) -> dict[str, Any]:
        """返回持久化规则（进程内缓存，省 Token）。"""
        return self._rules

    def get_few_shot(self) -> dict[str, Any]:
        """返回 Few-shot 示例库。"""
        return self._few_shot

    def _session_key(self, session_id: str) -> str:
        return f"mcp:session:{session_id}"

    async def create_session(self) -> str:
        """
        创建新 MCP 会话并返回 session_id。

        @returns 会话 ID，格式 sess_{16位hex}
        """
        session_id = f"sess_{uuid.uuid4().hex[:16]}"
        await self.ensure_session(session_id)
        return session_id

    async def session_exists(self, session_id: str) -> bool:
        """判断会话是否存在于 Redis。"""
        if self._redis is None:
            return False
        return bool(await self._redis.exists(self._session_key(session_id)))

    async def ensure_session(self, session_id: str) -> None:
        """
        会话不存在时自动创建空上下文。
        """
        if self._redis is None:
            raise RuntimeError("MCP Redis 未连接")
        key = self._session_key(session_id)
        if not await self._redis.exists(key):
            await self._redis.setex(
                key,
                self._settings.mcp.session_ttl,
                json.dumps({"steps": []}, ensure_ascii=False),
            )

    async def append_result(
        self,
        session_id: str,
        step: str,
        payload: dict[str, Any],
    ) -> None:
        """
        追加一步执行结果到会话上下文；失败时重试一次。
        """
        await self.ensure_session(session_id)
        assert self._redis is not None
        key = self._session_key(session_id)

        for attempt in range(2):
            try:
                raw = await self._redis.get(key)
                ctx = json.loads(raw) if raw else {"steps": []}
                ctx["steps"].append({"step": step, "result": payload})
                await self._redis.setex(
                    key,
                    self._settings.mcp.session_ttl,
                    json.dumps(ctx, ensure_ascii=False),
                )
                return
            except Exception:
                if attempt == 1:
                    raise
                logger.warning("append_result retry session=%s step=%s", session_id, step)

    async def get_context(self, session_id: str) -> dict[str, Any]:
        """读取会话完整上下文。"""
        if self._redis is None:
            return {"steps": []}
        raw = await self._redis.get(self._session_key(session_id))
        if not raw:
            return {"steps": []}
        return json.loads(raw)


_mcp: MCPContextManager | None = None


def get_mcp_manager() -> MCPContextManager:
    """获取 MCP 管理器单例。"""
    global _mcp
    if _mcp is None:
        _mcp = MCPContextManager()
    return _mcp
