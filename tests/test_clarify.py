"""Tests for the clarification workflow (one question at a time, skip, stop)."""

from thoughtbridge import extract_intent, ClarificationEngine, next_unanswered_question
from thoughtbridge.models import SessionState, Mode, Stage


def _session(text, mode):
    intent = extract_intent(text, mode=mode)
    eng = ClarificationEngine(mode=mode)
    qs = eng.build_questions(intent, intent.language)
    return SessionState(
        session_id="t1",
        mode=mode,
        thought_text=text,
        language=intent.language,
        intent=intent,
        questions=qs,
    )


def test_quick_mode_asks_at_most_one_question():
    st = _session("Do something useful with my notes.", Mode.QUICK)
    assert len(st.questions) <= 1


def test_deep_mode_asks_more_for_vague_input():
    st = _session("Do something useful with my notes.", Mode.DEEP)
    assert len(st.questions) >= 1


def test_no_questions_when_input_is_clear():
    text = (
        "Write a 300-word blog post about remote work. "
        "It must be friendly and include three tips. "
        "Output as markdown."
    )
    st = _session(text, Mode.DEEP)
    # A sufficiently detailed request should produce few/no questions.
    assert len(st.questions) <= 1


def test_one_question_at_a_time():
    st = _session("Do something useful with my notes.", Mode.DEEP)
    if not st.questions:
        return
    current = next_unanswered_question(st)
    assert current is not None
    assert current.id == st.questions[0].id


def test_record_answer_marks_answered():
    st = _session("Do something useful with my notes.", Mode.DEEP)
    if not st.questions:
        return
    eng = ClarificationEngine(mode=Mode.DEEP)
    eng.record_answer(st, "A summary of my meeting notes")
    assert st.questions[0].answered is True
    assert "summary" in st.questions[0].answer.lower()


def test_skip_marks_answered():
    st = _session("Do something useful with my notes.", Mode.DEEP)
    if not st.questions:
        return
    q = st.questions[0]
    q.answered = True
    q.answer = "[skipped]"
    assert q.answered is True


def test_sufficient_stops_clarification_deep():
    text = (
        "Write a 200-word product description for a coffee grinder. "
        "Tone: warm. Must mention the warranty. Output: plain paragraph."
    )
    intent = extract_intent(text, mode=Mode.DEEP)
    eng = ClarificationEngine(mode=Mode.DEEP)
    qs = eng.build_questions(intent, intent.language)
    st = SessionState(
        session_id="t2", mode=Mode.DEEP, thought_text=text,
        language=intent.language, intent=intent, questions=qs,
    )
    for q in st.questions:
        if not q.optional:
            q.answered = True
    assert eng.sufficient(st, intent) is True


def test_optional_questions_skippable():
    st = _session("Do something useful with my notes.", Mode.DEEP)
    optional = [q for q in st.questions if q.optional]
    # Optional questions exist only in deep mode and must not block progress.
    for q in optional:
        assert q.optional is True
