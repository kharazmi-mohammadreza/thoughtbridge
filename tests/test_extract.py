"""Tests for rule-based intent extraction (English + Persian + edge cases)."""

from thoughtbridge import extract_intent, detect_language
from thoughtbridge.models import Mode


def test_detects_persian_language():
    assert detect_language("سلام، می‌خواهم یک پرامپت بسازم") == "fa"


def test_detects_english_language():
    assert detect_language("Write a short proposal") == "en"


def test_empty_input_is_safe():
    intent = extract_intent("", mode=Mode.QUICK)
    assert intent.raw_text == ""
    assert intent.objective == ""
    assert intent.is_sufficient is True  # quick mode never blocks


def test_malformed_whitespace_only():
    intent = extract_intent("   \n\t  ", mode=Mode.DEEP)
    assert intent.objective == ""
    assert intent.is_sufficient is False


def test_english_objective_extracted():
    text = (
        "I want to write a project proposal for a mobile app that helps "
        "students manage deadlines. It should be persuasive but not too long."
    )
    intent = extract_intent(text, mode=Mode.QUICK)
    assert "project proposal" in intent.objective.lower()
    assert any("persuasive" in r.lower() for r in intent.requirements)


def test_english_requirements_preserved():
    text = "Write a report. It must include a summary. It should use plain language."
    intent = extract_intent(text, mode=Mode.QUICK)
    joined = " ".join(intent.requirements).lower()
    assert "summary" in joined
    assert "plain language" in joined


def test_english_constraints_detected():
    text = "Create a landing page copy. Maximum 150 words. No jargon."
    intent = extract_intent(text, mode=Mode.QUICK)
    joined = " ".join(intent.constraints).lower()
    assert "150" in joined or "jargon" in joined


def test_persian_objective_extracted():
    text = "می‌خواهم یک پیشنهاد پروژه برای اپلیکیشن موبایل بنویسم."
    intent = extract_intent(text, mode=Mode.QUICK)
    assert intent.language == "fa"
    assert intent.objective != ""
    assert "اپلیکیشن" in intent.objective


def test_persian_requirements_detected():
    text = "یک متن بنویس. باید رسمی باشد. بدون اصطلاحات تخصصی."
    intent = extract_intent(text, mode=Mode.QUICK)
    joined = " ".join(intent.requirements + intent.constraints)
    assert "رسمی" in joined or "اصطلاحات" in joined


def test_contradiction_flagged():
    text = "Make the summary very detailed. Make the summary not detailed."
    intent = extract_intent(text, mode=Mode.DEEP)
    assert len(intent.contradictions) >= 1


def test_no_false_context_from_substring():
    # 'persuasive' contains 'as'; context must not be falsely triggered.
    text = "Write a persuasive essay about climate policy."
    intent = extract_intent(text, mode=Mode.QUICK)
    assert "persuasive essay" not in intent.context or intent.context == ""


def test_missing_information_deep_mode():
    text = "Do something useful with my notes."
    intent = extract_intent(text, mode=Mode.DEEP)
    assert intent.is_sufficient is False
    assert len(intent.missing_information) >= 1


def test_quick_mode_always_sufficient():
    text = "Do something useful with my notes."
    intent = extract_intent(text, mode=Mode.QUICK)
    assert intent.is_sufficient is True
