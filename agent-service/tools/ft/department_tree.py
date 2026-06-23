"""
ft_query_department：查询部门树。

展示约定（已确认）：raw 保留完整树；table 仅展示一级部门（data 顶层节点）。
"""

from __future__ import annotations

from typing import Any

from clients.fr_manage import FrManageClient
from core.fr_transform import fr_result_to_agent
from core.response import AgentResponse, TableData
from tools.ft.base import BaseFTHandler

DEPARTMENT_ROOT_HEADERS = ["部门ID", "部门名称", "上级部门ID"]

DEPARTMENT_ROOT_FIELDS = ["id", "deptName", "parentId"]


class DepartmentTreeFTHandler(BaseFTHandler):
    """
    部门树 FT：GET /department/tree，无 Query 参数。
    """

    tool_id = "ft_query_department"

    @property
    def api_path(self) -> str:
        return "/department/tree"

    def normalize_params(self, params: dict[str, Any], client: FrManageClient) -> dict[str, Any]:
        """部门树接口无查询参数，不向 FrManage 传递分页等字段。"""
        _ = params, client
        return {}

    def build_response(self, fr_result: dict[str, Any], params: dict[str, Any]) -> AgentResponse:
        _ = params
        tree_data = fr_result.get("data")
        if not isinstance(tree_data, list):
            tree_data = []

        rows = [
            [node.get(field) for field in DEPARTMENT_ROOT_FIELDS]
            for node in tree_data
            if isinstance(node, dict)
        ]

        if not rows:
            summary = "未查询到部门信息"
        else:
            summary = f"共 {len(rows)} 个一级部门（子部门见 raw 树形结构）"

        return fr_result_to_agent(
            fr_result,
            summary=summary,
            table=TableData(headers=DEPARTMENT_ROOT_HEADERS, rows=rows),
        )
