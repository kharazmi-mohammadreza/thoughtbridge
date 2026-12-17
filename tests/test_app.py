"""App-level tests: state round-trip, language labels, config behaviour."""

import os

import app
from thoughtbridge.models import SessionState, Mode, Stage
from thoughtbridge import detect_language, get_mode, is_ai_mode_available


def test_state_round_trip_preserves_fields():
    st = SessionState(
        session_id="abc", mode=Mode.DEEP, thought_text="hello",
        language="en", stage=Stage.GENERATE,
        generated_prompt="### Objective\nhi",
        assumptions=["a"], improvement_suggestions=["b"],
    )
    d = app._state_to_dict(st)
    back = app._dict_to_state(d)
    assert back.session_id == "abc"
    assert back.mode == Mode.DEEP
    assert back.thought_text == "hello"
    assert back.generated_prompt == "### Objective\nhi"
    assert back.assumptions == ["a"]


def test_state_round_trip_with_intent():
    from thoughtbridge import extract_intent
    intent = extract_intent("Write a short report about sales.", mode=Mode.QUICK)
    st = SessionState(session_id="x", thought_text=intent.raw_text, intent=intent)
    d = app._state_to_dict(st)
    back = app._dict_to_state(d)
    assert back.intent is not None
    assert back.intent.objective == intent.objective


def test_mode_from_env(monkeypatch):
    monkeypatch.setenv("THOUGHTBRIDGE_MODE", "deep")
    assert get_mode() == "deep"


def test_ai_mode_unavailable_without_token(monkeypatch):
    monkeypatch.delenv("HF_API_TOKEN", raising=False)
    monkeypatch.delenv("THOUGHTBRIDGE_HF_TOKEN", raising=False)
    assert is_ai_mode_available() is False


def test_ai_mode_available_with_token(monkeypatch):
    monkeypatch.setenv("HF_API_TOKEN", "test-token")
    assert is_ai_mode_available() is True


def test_banner_renders():
    html = app._banner("info", "hello <world>")
    assert "hello &lt;world&gt;" in html


def test_persian_label_lookup():
    assert app.t("fa", "title") == "ThoughtBridge"
    assert app.t("en", "title") == "ThoughtBridge"
