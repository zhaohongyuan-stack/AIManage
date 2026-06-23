"""
FT 执行器注册与调度。

已实现的 FT 在此注册；未注册的 FT 返回 501。
"""

from __future__ import annotations

from clients.fr_manage import FrManageClient
from core.response import AgentResponse
from core.tool_registry import ToolDefinition, get_tool_registry
from tools.ft.base import BaseFTHandler
from tools.ft.department_tree import DepartmentTreeFTHandler
from tools.ft.inbound_detail import InboundDetailFTHandler
from tools.ft.inbound_list import InboundListFTHandler
from tools.ft.inventory_list import InventoryListFTHandler
from tools.ft.inventory_record import InventoryRecordFTHandler
from tools.ft.inventory_warning import InventoryWarningFTHandler
from tools.ft.product_list import ProductListFTHandler
from tools.ft.purchase_detail import PurchaseDetailFTHandler
from tools.ft.purchase_list import PurchaseListFTHandler
from tools.ft.receive_detail import ReceiveDetailFTHandler
from tools.ft.receive_list import ReceiveListFTHandler
from tools.ft.supplier_list import SupplierListFTHandler

# 已实现的 FT 处理器
_FT_HANDLERS: dict[str, BaseFTHandler] = {
    InventoryListFTHandler.tool_id: InventoryListFTHandler(),
    InventoryWarningFTHandler.tool_id: InventoryWarningFTHandler(),
    InventoryRecordFTHandler.tool_id: InventoryRecordFTHandler(),
    DepartmentTreeFTHandler.tool_id: DepartmentTreeFTHandler(),
    ProductListFTHandler.tool_id: ProductListFTHandler(),
    PurchaseListFTHandler.tool_id: PurchaseListFTHandler(),
    PurchaseDetailFTHandler.tool_id: PurchaseDetailFTHandler(),
    InboundListFTHandler.tool_id: InboundListFTHandler(),
    InboundDetailFTHandler.tool_id: InboundDetailFTHandler(),
    ReceiveListFTHandler.tool_id: ReceiveListFTHandler(),
    ReceiveDetailFTHandler.tool_id: ReceiveDetailFTHandler(),
    SupplierListFTHandler.tool_id: SupplierListFTHandler(),
}


def list_implemented_ft_ids() -> list[str]:
    """返回已实现转发逻辑的 FT ID 列表。"""
    return list(_FT_HANDLERS.keys())


async def execute_ft(
    ft_id: str,
    params: dict,
    *,
    trace_id: str | None = None,
    client: FrManageClient | None = None,
) -> AgentResponse:
    """
    调度执行指定 Function Tool。

    @param ft_id 工具 ID
    @param params Query 参数字典
    @param trace_id 请求追踪 ID
    @param client 可选 FrManage 客户端（测试注入）
    """
    registry = get_tool_registry()
    tool = registry.get(ft_id)
    if tool is None or tool.type != "function_tool":
        return AgentResponse.failure(msg=f"未找到 Function Tool: {ft_id}", code=404)

    handler = _FT_HANDLERS.get(ft_id)
    if handler is None:
        return AgentResponse.failure(
            msg=f"FT [{ft_id}] 尚未实现，请等待后续增量开发",
            code=501,
        )

    return await handler.execute(params, client=client, trace_id=trace_id)
