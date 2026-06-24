"""
OpenAI 兼容 Chat Completions 客户端。

用于 DeepSeek 等兼容接口的意图识别与后续 LLM 调用。
"""

from __future__ import annotations

import json
import logging
import re
from typing import Any

import httpx

from core.config import ModelConfig, get_settings

logger = logging.getLogger(__name__)

_JSON_BLOCK_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)\s*```", re.IGNORECASE)


class LLMClient:
    """
    调用 OpenAI 格式 /chat/completions 接口。
    """

    def __init__(self, model_config: ModelConfig | None = None) -> None:
        self._config = model_config or get_settings().model

    def _api_url(self) -> str:
        base = self._config.api_base.rstrip("/")
        if base.endswith("/v1"):
            return f"{base}/chat/completions"
        return f"{base}/v1/chat/completions"

    async def chat_completion(
        self,
        messages: list[dict[str, str]],
        *,
        model: str | None = None,
        max_tokens: int | None = None,
        temperature: float = 0.1,
    ) -> str:
        """
        发送聊天补全请求，返回 assistant 文本内容。

        @param messages OpenAI 格式消息列表
        @returns 模型回复文本
        @raises RuntimeError API Key 未配置或请求失败
        """
        if not self._config.api_key:
            raise RuntimeError("LLM API Key 未配置，请设置 DEEPSEEK_API_KEY")

        profile = self._config.query
        payload = {
            "model": model or profile.model,
            "messages": messages,
            "max_tokens": max_tokens or profile.max_tokens,
            "temperature": temperature,
        }
        headers = {
            "Authorization": f"Bearer {self._config.api_key}",
            "Content-Type": "application/json",
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(self._api_url(), json=payload, headers=headers)
            resp.raise_for_status()
            data = resp.json()

        choices = data.get("choices") or []
        if not choices:
            raise RuntimeError("LLM 返回空 choices")
        content = choices[0].get("message", {}).get("content", "")
        if not content:
            raise RuntimeError("LLM 返回空 content")
        return content

    @staticmethod
    def parse_json_content(text: str) -> dict[str, Any]:
        """
        从模型文本中解析 JSON（支持 markdown 代码块包裹）。

        @param text 模型原始输出
        @returns 解析后的字典
        """
        stripped = text.strip()
        match = _JSON_BLOCK_RE.search(stripped)
        if match:
            stripped = match.group(1).strip()
        return json.loads(stripped)
