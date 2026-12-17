"""End-to-end app callback tests (state round-trip through Gradio handlers)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import app
from thoughtbridge.models import Mode


def _deep_flow():
    """Run a full deep-mode clarification flow on a vague request."""
    # Stage 1: analyze a vague request (deep mode should ask questions).
    thought = "Do something useful with my notes."
    understanding, clarify, answer_val, prompt, final, sdict, banner = app.start_session(
        thought, "deep", {}
    )

    # Deep mode should produce at least one clarifying question.
    assert sdict["language"] == "en"
    assert sdict["stage"] in ("clarify", "generate")
    if sdict["questions"]:
        assert clarify  # question card rendered
        # Answer the question.
        out = app.save_answer("A summary of my meeting notes", sdict)
        assert len(out) == 6  # answer_box, clarify, prompt, final, state, banner
    return sdict


def test_analyze_returns_seven_outputs():
    out = app.start_session("Write a short poem about the sea.", "quick", {})
    assert len(out) == 7


def test_quick_mode_prompt_generates():
    out = app.start_session(
        "Write a 300-word blog post about remote work. "
        "It must be friendly and include three tips. Output as markdown.",
        "quick",
        {},
    )
    assert len(out) == 7
    (
        _u,
        _c,
        _ans,
        _p,
        _f,
        state,
        _b,
    ) = out
    # Quick mode on a clear request: understand shown, nothing built yet.
    assert _ans == ""  # answer_box empty
    assert _p == ""  # prompt built only after user hits "generate"
    assert state["stage"] in ("clarify", "generate")
    # Constructing now renders the prompt.
    built = app.construct_prompt(state)
    assert len(built) == 3
    assert built[0]


def test_deep_flow_with_answers():
    sdict = _deep_flow()


def test_construct_after_deep_flow():
    sdict = _deep_flow()
    # Force construct from the current state.
    out = app.construct_prompt(sdict)
    assert len(out) == 3
    assert out[2]  # state dict


def test_quick_asks_at_most_one_question():
    out = app.start_session("Do something useful with my notes.", "quick", {})
    assert len(out[5]["questions"]) <= 1


def test_deep_asks_more_questions():
    out = app.start_session("Do something useful with my notes.", "deep", {})
    assert len(out[5]["questions"]) > 1


def test_clear_returns_eight_outputs():
    out = app.clear_all()
    assert len(out) == 8


def test_skip_returns_five_outputs():
    sdict = _deep_flow()
    if sdict["questions"]:
        out = app.skip_question(sdict)
        assert len(out) == 5
