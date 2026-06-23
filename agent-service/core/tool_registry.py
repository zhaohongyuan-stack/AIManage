"""
工具注册表。

从 config/tools.yaml 加载 FT/Skill 元数据，供状态机与路由使用。
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from core.config import get_tools_config


@dataclass
class ToolDefinition:
    """单个工具定义。"""

    tool_id: str
    type: str
    name: str
    short_description: str
    full_definition: dict[str, Any] = field(default_factory=dict)
    execution: dict[str, Any] = field(default_factory=dict)
    status: str = "active"
    note: str = ""


class ToolRegistry:
    """
    工具注册表：管理 FT 与 Skill 元数据。
    """

    def __init__(self) -> None:
        self._tools: dict[str, ToolDefinition] = {}
        self._load()

    def _load(self) -> None:
        """从 YAML 加载工具列表。"""
        raw = get_tools_config()
        for item in raw.get("tools", []):
            tool = ToolDefinition(
                tool_id=item["tool_id"],
                type=item.get("type", "function_tool"),
                name=item.get("name", ""),
                short_description=item.get("short_description", ""),
                full_definition=item.get("full_definition", {}),
                execution=item.get("execution", {}),
            )
            self._tools[tool.tool_id] = tool

        for item in raw.get("skills", []):
            skill = ToolDefinition(
                tool_id=item["skill_id"],
                type=item.get("type", "skill"),
                name=item.get("name", ""),
                short_description=item.get("short_description", ""),
                status=item.get("status", "placeholder"),
                note=item.get("note", ""),
            )
            self._tools[skill.tool_id] = skill

    def get(self, tool_id: str) -> ToolDefinition | None:
        """按 ID 获取工具定义。"""
        return self._tools.get(tool_id)

    def list_ft(self) -> list[ToolDefinition]:
        """列出所有 Function Tool。"""
        return [t for t in self._tools.values() if t.type == "function_tool"]

    def list_skills(self) -> list[ToolDefinition]:
        """列出所有 Skill。"""
        return [t for t in self._tools.values() if t.type == "skill"]

    def list_short_descriptions(self) -> list[dict[str, str]]:
        """返回轻量工具清单，供意图识别/模型筛选。"""
        return [
            {
                "tool_id": t.tool_id,
                "type": t.type,
                "short_description": t.short_description,
            }
            for t in self._tools.values()
        ]


_registry: ToolRegistry | None = None


def get_tool_registry() -> ToolRegistry:
    """获取工具注册表单例。"""
    global _registry
    if _registry is None:
        _registry = ToolRegistry()
    return _registry
