"""Few-shot 加载与格式化测试。"""

from core.few_shot import format_few_shot_prompt_section, load_few_shot_config


def test_load_few_shot_has_examples():
    config = load_few_shot_config()
    assert "examples" in config
    assert len(config["examples"]) >= 3


def test_format_includes_positive_and_negative():
    text = format_few_shot_prompt_section()
    assert "洗发水还有多少" in text
    assert "stock_query" in text
    assert "错误：" in text or "错误" in text
    assert "采购单还有多少" in text


def test_intent_recognizer_prompt_includes_few_shot():
    from core.intent_recognizer import IntentRecognizer

    prompt = IntentRecognizer()._build_system_prompt(include_few_shot=True)
    assert "Few-shot" in prompt
    assert "inventory_health_query" in prompt
