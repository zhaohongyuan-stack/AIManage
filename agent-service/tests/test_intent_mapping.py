"""意图映射加载测试。"""

from core.intent_mapping import get_intent_mapping, list_ft_intents


def test_ft_intents_count():
    mapping = get_intent_mapping()
    ft_count = sum(1 for c in mapping.values() if c.get("type") == "ft")
    assert ft_count == 12


def test_list_ft_intents_has_stock_query():
    names = {item["intent"] for item in list_ft_intents()}
    assert "stock_query" in names
    assert "purchase_query" in names


def test_list_skill_intents():
    from core.intent_mapping import list_skill_intents

    names = {item["intent"] for item in list_skill_intents()}
    assert "inventory_health_query" in names
    assert len(list_skill_intents()) == 4
