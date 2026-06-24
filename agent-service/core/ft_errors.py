"""
FT / Chat 失败时的用户友好提示。

将技术错误码与后端原始消息映射为可读文案，供状态机与排查文档共用。
"""

from __future__ import annotations

from core.fr_errors import classify_fr_manage_code, hint_for_fr_manage_code
from core.response import AgentResponse
from core.tool_registry import get_tool_registry

# agent 侧常见错误码 → 用户操作建议
_ERROR_HINTS: dict[int, str] = {
    40001: "请换一种说法，或直接在 Swagger 使用 /api/tools/{ft_id} 查询",
    404: "请确认工具 ID 是否正确",
    40404: "会话不存在或已过期，请重新 POST /api/mcp/session",
    501: "该能力属于 Skill 分析，业务口径待指导书；可先用 FT 查基础数据",
    504: "查询超时，请稍后重试或缩小查询范围（减少 pageSize、缩短时间区间）",
    50000: "服务内部异常，请查看 agent 日志或联系维护人员",
    50001: "无法连接 FrManage，请确认后端已在 :8080 启动且 /health 中 fr_manage 为 ok",
    50002: "执行完成但未返回数据，请重试或查看 MCP 上下文中的错误步骤",
    50003: "FrManage 返回非 JSON 或空错误体，请查后端 HTTP 状态与日志",
    50301: hint_for_fr_manage_code(50301),
    50302: hint_for_fr_manage_code(50302),
    40301: hint_for_fr_manage_code(40301),
}


def tool_display_name(tool_id: str) -> str:
    """
    获取工具中文名，用于错误提示。

    @param tool_id 工具 ID
    @returns 注册表中的 name，缺省为 tool_id
    """
    tool = get_tool_registry().get(tool_id)
    if tool and tool.name:
        return tool.name
    return tool_id


def friendly_ft_failure_message(tool_id: str, response: AgentResponse) -> str:
    """
    将 FT 失败响应转为用户友好提示。

    @param tool_id 执行的 FT ID
    @param response FT 执行结果
    @returns 面向用户的完整提示句
    """
    name = tool_display_name(tool_id)
    code = response.code
    backend_msg = (response.msg or "").strip()
    hint = _ERROR_HINTS.get(code) or (
        hint_for_fr_manage_code(code) if code >= 40301 else "请检查查询条件或稍后重试"
    )

    if code == 504:
        return f"「{name}」查询超时。{hint}"
    if code == 50001:
        return f"「{name}」无法访问进销存后端。{hint}"
    if code == 50003:
        return f"「{name}」FrManage HTTP 响应异常。{hint}"
    if code == 50302:
        category = classify_fr_manage_code(code).category
        return f"「{name}」{category}：{backend_msg or '数据库操作失败'}。{hint}"
    if code == 50301:
        category = classify_fr_manage_code(code).category
        return f"「{name}」{category}：{backend_msg or 'Redis 不可用'}。{hint}"
    if 40301 <= code < 50400 or (41000 <= code < 43000):
        category = classify_fr_manage_code(code).category
        detail = backend_msg or f"FrManage code={code}"
        return f"「{name}」{category}：{detail}。{hint}"
    if backend_msg and backend_msg not in ("成功", "查询失败"):
        return f"「{name}」查询未成功：{backend_msg}。{hint}"
    return f"「{name}」查询未成功（错误码 {code}）。{hint}"


def friendly_chat_failure_message(
    tool_id: str | None,
    response: AgentResponse,
    *,
    intent: str | None = None,
) -> str:
    """
    Chat 链路失败时的友好提示（含意图上下文）。

    @param tool_id 失败步骤的 FT ID，无意图执行时可为 None
    @param response 失败响应
    @param intent 识别到的意图标签
    @returns 用户可读提示
    """
    if tool_id:
        base = friendly_ft_failure_message(tool_id, response)
        if intent:
            return f"{base}（意图：{intent}）"
        return base

    hint = _ERROR_HINTS.get(response.code, response.msg or "请稍后重试")
    return hint


def error_hint_for_code(code: int) -> str:
    """
    按错误码返回操作建议（供排查文档引用）。

    @param code agent 错误码
    @returns 建议操作文案
    """
    return _ERROR_HINTS.get(code, "查看 agent 与 FrManage 日志定位原因")
