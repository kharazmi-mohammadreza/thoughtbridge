"""Tests for prompt composition: structure, preservation, no invention."""

from thoughtbridge import extract_intent, compose_prompt
from thoughtbridge.models import SessionState, Mode


def _compose(text, mode=Mode.QUICK):
    intent = extract_intent(text, mode=mode)
    st = SessionState(
        session_id="t", mode=mode, thought_text=text,
        language=intent.language, intent=intent,
    )
    return intent, compose_prompt(intent, st)


def test_prompt_has_core_sections():
    _, plan = _compose("Write a short proposal for a mobile app.")
    prompt = plan.generated_prompt
    assert "### Objective" in prompt
    assert "### Quality Criteria" in prompt


def test_prompt_preserves_user_requirements():
    text = "Write a report. It must include a summary and a conclusion."
    _, plan = _compose(text)
    assert "summary" in plan.generated_prompt.lower()
    assert "conclusion" in plan.generated_prompt.lower()


def test_prompt_does_not_invent_requirements():
    text = "Write a short poem about the sea."
    _, plan = _compose(text)
    # We never add invented must-haves such as 'SEO', 'budget', etc.
    for forbidden in ["seo", "budget", "deadline", "kpi"]:
        assert forbidden not in plan.generated_prompt.lower()


def test_missing_information_listed_as_assumptions():
    text = "Do something useful."
    _, plan = _compose(text, mode=Mode.DEEP)
    assert any("not provided" in a.lower() or "missing" in a.lower()
               for a in plan.assumptions)


def test_empty_input_prompt_is_honest():
    _, plan = _compose("")
    # Should not crash; should say the objective was not stated.
    assert "did not state" in plan.generated_prompt.lower() or plan.generated_prompt == ""


def test_persian_prompt_generated():
    text = "می‌خواهم یک متن کوتاه درباره فناوری بنویسم."
    intent, plan = _compose(text)
    assert intent.language == "fa"
    assert "### Objective" in plan.generated_prompt
    assert "فناوری" in plan.generated_prompt


def test_prompt_is_portable_plain_text():
    _, plan = _compose("Write a product description for a lamp.")
    # No provider-specific tokens or JSON wrappers.
    assert "```" not in plan.generated_prompt
    assert plan.generated_prompt.strip().startswith("###")


def test_sections_only_when_relevant():
    # A request with no constraints must not emit a Constraints section.
    text = "Write a short friendly greeting."
    _, plan = _compose(text)
    assert "### Constraints" not in plan.generated_prompt
