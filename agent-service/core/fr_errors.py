"""
FrManage 业务错误码分类与用户可读文案。

将后端 JSON 中的 code/message 映射为带「错误类别」的 agent 提示，便于区分
连接失败、数据库异常、Redis 不可用与业务校验失败。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class FrManageErrorInfo:
    """
    FrManage 错误分类结果。

    @param category 错误类别（如「数据库错误」）
    @param hint 面向运维/开发的操作建议
    """

    category: str
    hint: str


# FrManage BizErrorCode 及常见段 → 排查建议（与 FrManage common.enums.BizErrorCode 对齐）
_FR_CODE_HINTS: dict[int, FrManageErrorInfo] = {
    40301: FrManageErrorInfo("权限不足", "检查 operatorUserId 及角色是否有权操作"),
    41001: FrManageErrorInfo("业务校验失败", "申请部门不存在，请核对 deptId"),
    41002: FrManageErrorInfo("业务校验失败", "申请人不存在，请核对 userId"),
    41003: FrManageErrorInfo("业务校验失败", "申请人已禁用"),
    41004: FrManageErrorInfo("业务校验失败", "供应商不存在"),
    41005: FrManageErrorInfo("业务校验失败", "商品不存在或已禁用"),
    41006: FrManageErrorInfo("业务校验失败", "采购单号生成失败，检查 Redis 与流水号"),
    41007: FrManageErrorInfo("业务校验失败", "采购单保存失败，查看 FrManage 日志"),
    42001: FrManageErrorInfo("业务规则冲突", "供应商已被采购单引用，无法删除"),
    50301: FrManageErrorInfo("Redis 不可用", "请确认 Redis 已启动且 FrManage 可连接 :6379"),
    50302: FrManageErrorInfo(
        "数据库错误",
        "请查看 FrManage 后端日志中的 SQL 异常（MyBatis @Select 含 <、> 比较符时需 CDATA）",
    ),
}


def classify_fr_manage_code(code: int) -> FrManageErrorInfo:
    """
    按 FrManage 错误码推断错误类别与排查建议。

    @param code FrManage Result.code
    @returns 分类信息
    """
    if code in _FR_CODE_HINTS:
        return _FR_CODE_HINTS[code]
    if 41000 <= code < 42000:
        return FrManageErrorInfo("业务校验失败", "对照 FrManage 接口文档检查参数与关联数据")
    if 42000 <= code < 43000:
        return FrManageErrorInfo("业务规则冲突", "检查数据关联状态与业务约束")
    if 50300 <= code < 50400:
        return FrManageErrorInfo("基础设施异常", "查看 FrManage 日志中的中间件/数据库栈信息")
    return FrManageErrorInfo("后端业务错误", "查看 FrManage 返回 message 与后端应用日志")


def format_fr_manage_failure(result: dict[str, Any]) -> tuple[int, str]:
    """
    将 FrManage 失败 JSON 转为 agent 侧 (code, msg)。

    msg 格式：[类别] 后端原文（FrManage code=xxx）

    @param result FrManage 原始 JSON（code != 200）
    @returns (错误码, 用户可读消息)
    """
    raw_code = result.get("code")
    code = int(raw_code) if raw_code is not None else 1
    backend_msg = (result.get("message") or "查询失败").strip()
    info = classify_fr_manage_code(code)
    msg = f"[{info.category}] {backend_msg}（FrManage code={code}）"
    return code, msg


def hint_for_fr_manage_code(code: int) -> str:
    """
    返回 FrManage 错误码对应的操作建议（供 ft_errors / 排查文档复用）。

    @param code FrManage 错误码
    @returns 建议文案
    """
    return classify_fr_manage_code(code).hint
