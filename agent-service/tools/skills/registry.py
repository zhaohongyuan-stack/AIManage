"""
Skill 注册表。
"""

from __future__ import annotations

from tools.skills.dept_consumption import DeptConsumptionSkill
from tools.skills.inventory_health import InventoryHealthSkill
from tools.skills.monthly_summary import MonthlySummarySkill
from tools.skills.skill_base import BaseSkill
from tools.skills.supplier_compare import SupplierCompareSkill

SKILL_REGISTRY: dict[str, BaseSkill] = {
    "skill_dept_consumption": DeptConsumptionSkill(),
    "skill_inventory_health": InventoryHealthSkill(),
    "skill_supplier_compare": SupplierCompareSkill(),
    "skill_monthly_summary": MonthlySummarySkill(),
}
