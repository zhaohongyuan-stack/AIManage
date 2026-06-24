"""
状态机执行引擎（Phase 2b）。

意图识别 → 生成任务清单 → 逐步执行 FT → 写入 MCP → 返回结果。
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from core.ft_errors import friendly_chat_failure_message
from core.intent_mapping import get_intent_mapping
from core.intent_recognizer import IntentRecognizer, IntentResult
from core.mcp_dialogue import build_turn_summary
from core.response import AgentData, AgentResponse, TableData
from tools.ft.executor import execute_ft
from tools.ft.mcp_hook import append_ft_result_to_mcp
from tools.skills.registry import SKILL_REGISTRY

logger = logging.getLogger(__name__)


@dataclass
class TaskItem:
    """状态机任务项。"""

    task_id: str
    tool_id: str
    params: dict[str, Any] = field(default_factory=dict)
    status: str = "pending"


class StateMachineEngine:
    """
    根据意图生成任务清单并逐步执行 FT。
    Skill 多步编排待指导书后填充。
    """

    def __init__(self, recognizer: IntentRecognizer | None = None) -> None:
        self._recognizer = recognizer or IntentRecognizer()

    async def recognize_intent(
        self,
        user_input: str,
        *,
        session_id: str | None = None,
        mcp=None,
    ) -> IntentResult:
        """识别意图（可选 MCP 会话上下文）。"""
        return await self._recognizer.recognize(
            user_input,
            session_id=session_id,
            mcp=mcp,
        )

    async def _record_dialogue_turn(
        self,
        mcp,
        session_id: str | None,
        user_input: str,
        intent: IntentResult,
        response: AgentResponse,
    ) -> None:
        """
        将本轮对话摘要写入 MCP（非全量 table/raw）。

        @param mcp MCP 管理器
        @param session_id 会话 ID
        @param user_input 用户原话
        @param intent 识别结果
        @param response 最终响应
        """
        if mcp is None or not session_id:
            return
        await mcp.append_dialogue_turn(
            session_id,
            {
                "user": user_input,
                "intent": intent.intent,
                "confidence": intent.confidence,
                "summary": build_turn_summary(response, intent),
                "ok": response.code == 0,
            },
        )

    def build_task_list(self, intent: IntentResult) -> list[TaskItem]:
        """
        根据意图生成预设任务清单。

        @param intent 意图识别结果
        @returns 任务列表；Skill/unknown 返回空列表
        """
        if intent.intent == "unknown":
            return []

        cfg = get_intent_mapping().get(intent.intent, {})
        intent_type = cfg.get("type")

        if intent_type == "skill":
            return []

        if intent_type != "ft":
            return []

        tool_id = cfg.get("tool_id")
        if not tool_id:
            return []

        allowed = set(cfg.get("params") or [])
        params = {k: v for k, v in intent.entities.items() if k in allowed or not allowed}
        if "pageNum" in allowed and "pageNum" not in params:
            params.setdefault("pageNum", 1)
        if "pageSize" in allowed and "pageSize" not in params:
            params.setdefault("pageSize", 10)

        return [
            TaskItem(
                task_id="T1",
                tool_id=tool_id,
                params=params,
                status="pending",
            )
        ]

    def _resolve_skill_params(self, intent: IntentResult, cfg: dict[str, Any]) -> dict[str, Any]:
        """
        从意图实体中提取 Skill 允许的参数。

        @param intent 意图识别结果
        @param cfg intents.yaml 中该意图配置
        @returns 过滤后的参数字典
        """
        allowed = set(cfg.get("params") or [])
        if not allowed:
            return dict(intent.entities)
        return {k: v for k, v in intent.entities.items() if k in allowed}

    async def _run_skill(
        self,
        intent: IntentResult,
        cfg: dict[str, Any],
        *,
        session_id: str | None,
        mcp=None,
        trace_id: str | None = None,
        user_input: str = "",
    ) -> AgentResponse:
        """
        调度 Skill 执行并写入 MCP。

        @param intent 意图识别结果
        @param cfg 意图配置
        """
        skill_id = cfg.get("skill_id")
        if not skill_id:
            return AgentResponse.failure(msg="Skill 配置缺少 skill_id", code=50003)

        skill = SKILL_REGISTRY.get(skill_id)
        if skill is None:
            return AgentResponse.failure(msg=f"Skill 未注册: {skill_id}", code=404)

        params = self._resolve_skill_params(intent, cfg)
        if not session_id:
            return AgentResponse.failure(msg="Skill 执行需要 MCP 会话 sessionId", code=40003)

        try:
            result = await skill.execute(
                session_id,
                params,
                mcp=mcp,
                trace_id=trace_id,
            )
        except Exception:
            logger.exception("skill execute failed skill_id=%s", skill_id)
            result = AgentResponse.failure(msg="Skill 执行异常，请稍后重试", code=50000)

        if mcp is not None and session_id:
            await append_ft_result_to_mcp(mcp, session_id, skill_id, result)

        if result.code != 0:
            if result.data is None:
                result.data = AgentData()
            raw = result.data.raw if isinstance(result.data.raw, dict) else {}
            raw.update(
                {
                    "intent": intent.intent,
                    "skill_id": skill_id,
                    "session_id": session_id,
                    "user_input": user_input,
                }
            )
            result.data.raw = raw
            return result

        raw_out: dict[str, Any] = {
            "intent": intent.intent,
            "confidence": intent.confidence,
            "skill_id": skill_id,
            "user_input": user_input,
            "session_id": session_id,
        }
        if result.data and result.data.raw is not None:
            raw_out["skill_raw"] = result.data.raw

        return AgentResponse.success(
            summary=result.data.summary if result.data else "",
            table=result.data.table if result.data and isinstance(result.data.table, TableData) else TableData(),
            raw=raw_out,
        )

    async def run(
        self,
        user_input: str,
        session_id: str | None = None,
        *,
        mcp=None,
        trace_id: str | None = None,
    ) -> AgentResponse:
        """
        执行完整状态机链路。

        @param user_input 用户自然语言
        @param session_id MCP 会话 ID（可选，有则写入执行步骤）
        @param mcp MCPContextManager 实例
        @param trace_id 请求追踪 ID
        """
        intent = await self.recognize_intent(
            user_input,
            session_id=session_id,
            mcp=mcp,
        )

        if intent.intent == "unknown":
            response = AgentResponse(
                code=40001,
                msg="未能识别查询意图，请换一种说法或直接使用 /api/tools/{ft_id}",
                data=AgentData(raw={"session_id": session_id}) if session_id else None,
            )
            await self._record_dialogue_turn(mcp, session_id, user_input, intent, response)
            return response

        cfg = get_intent_mapping().get(intent.intent, {})
        if cfg.get("type") == "skill":
            response = await self._run_skill(
                intent,
                cfg,
                session_id=session_id,
                mcp=mcp,
                trace_id=trace_id,
                user_input=user_input,
            )
            await self._record_dialogue_turn(mcp, session_id, user_input, intent, response)
            return response

        tasks = self.build_task_list(intent)
        if not tasks:
            return AgentResponse.failure(msg="无法生成任务清单", code=50001)

        last_response: AgentResponse | None = None
        executed: list[dict[str, Any]] = []

        for task in tasks:
            try:
                result = await execute_ft(task.tool_id, task.params, trace_id=trace_id)
            except Exception:
                logger.exception(
                    "state_machine execute_ft unexpected error tool=%s",
                    task.tool_id,
                )
                result = AgentResponse.failure(msg="服务内部错误，请稍后重试", code=50000)

            task.status = "done" if result.code == 0 else "failed"
            executed.append(
                {
                    "task_id": task.task_id,
                    "tool_id": task.tool_id,
                    "params": task.params,
                    "status": task.status,
                    "error_code": result.code if result.code != 0 else None,
                    "error_msg": result.msg if result.code != 0 else None,
                }
            )

            if mcp is not None and session_id:
                await append_ft_result_to_mcp(mcp, session_id, task.tool_id, result)

            if result.code != 0:
                friendly_msg = friendly_chat_failure_message(
                    task.tool_id,
                    result,
                    intent=intent.intent,
                )
                raw: dict[str, Any] = {
                    "intent": intent.intent,
                    "confidence": intent.confidence,
                    "tasks": executed,
                    "failed_tool_id": task.tool_id,
                    "error_code": result.code,
                    "error_detail": result.msg,
                }
                if session_id:
                    raw["session_id"] = session_id
                response = AgentResponse(
                    code=result.code,
                    msg=friendly_msg,
                    data=AgentData(summary=friendly_msg, raw=raw),
                )
                await self._record_dialogue_turn(mcp, session_id, user_input, intent, response)
                return response

            last_response = result

        if last_response is None or last_response.data is None:
            return AgentResponse.failure(msg="执行完成但无结果", code=50002)

        data = last_response.data
        raw_out: dict[str, Any] = {
            "intent": intent.intent,
            "confidence": intent.confidence,
            "tasks": executed,
            "user_input": user_input,
        }
        if session_id:
            raw_out["session_id"] = session_id
        if isinstance(data.raw, dict):
            raw_out["ft_raw"] = data.raw
        elif data.raw is not None:
            raw_out["ft_raw"] = data.raw

        # 第 4 步：校验最终输出（防止编造 / 低置信度误识别）
        validation = self._validate_output(intent, last_response)
        if not validation["passed"]:
            logger.warning(
                "output validation failed intent=%s reason=%s",
                intent.intent, validation["reason"],
            )
            raw_out["validation"] = validation
            response = AgentResponse(
                code=50003,
                msg=validation["message"],
                data=AgentData(raw=raw_out),
            )
            await self._record_dialogue_turn(mcp, session_id, user_input, intent, response)
            return response

        response = AgentResponse.success(
            summary=data.summary,
            table=data.table if isinstance(data.table, TableData) else TableData(),
            raw=raw_out,
        )
        await self._record_dialogue_turn(mcp, session_id, user_input, intent, response)
        return response

    def _validate_output(self, intent: IntentResult, response: AgentResponse) -> dict:
        """
        校验 FT 执行结果是否可信。

        只检查 FT 返回的真实数据 + intent 置信度，不修改数据。
        """
        # 1. 置信度过低 → 不可靠
        if intent.confidence < 0.3:
            return {
                "passed": False,
                "reason": "low_confidence",
                "message": "我没太理解你的意思，请换一种说法，或直接查：库存/采购/入库/领用/供应商/商品/部门",
            }

        # 2. 空数据但摘要没写"未查询到"或"无"或"共 0 条" → 表述不准确
        if response.data and response.data.table and not response.data.table.rows:
            summary_ok = any(kw in response.data.summary for kw in ["未查询到", "无", "共 0"])
            if not summary_ok:
                return {
                    "passed": False,
                    "reason": "empty_data_missing_prompt",
                    "message": "查询结果为空，请调整筛选条件后重试",
                }

        # 3. 通过
        return {"passed": True}
