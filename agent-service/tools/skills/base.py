"""Skill 包：从 registry 导出注册表，从 skill_base 导出基类。"""

from tools.skills.registry import SKILL_REGISTRY
from tools.skills.skill_base import BaseSkill

__all__ = ["BaseSkill", "SKILL_REGISTRY"]
