"""ThoughtBridge — Gradio dashboard.

Think Naturally. Prompt Intelligently.

Dark-navy, blue-accented, bilingual (EN/FA) UI with RTL/LTR support.
Four sections: Thought Input -> Understanding & Clarification ->
Prompt Construction -> Final Result.

No persistence. No hardcoded credentials. Basic Mode (rule-based) is the
default; AI Mode is opt-in via HF_API_TOKEN / THOUGHTBRIDGE_HF_TOKEN.
"""

from __future__ import annotations

import json
import os
import sys
import time
import uuid
from html import escape
from typing import Optional

# Allow running both as `python app.py` and `python thoughtbridge/app.py`.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from thoughtbridge import (
    extract_intent,
    ClarificationEngine,
    next_unanswered_question,
    compose_prompt,
    get_mode,
    get_hf_settings,
    is_ai_mode_available,
    detect_language,
    SESSION_MANAGER,
    SessionState,
    Stage,
    Mode,
)
from thoughtbridge.models import Intent, Question, PromptPlan

try:
    import gradio as gr
except Exception:  # pragma: no cover - handled by CLI fallback
    gr = None  # type: ignore

# ---------------------------------------------------------------------------
# Labels (English first, Persian second)
# ---------------------------------------------------------------------------
L = {
    "en": {
        "brand": "XWORAZM | AI-Assisted Software Developer",
        "title": "ThoughtBridge",
        "tag": "Think Naturally. Prompt Intelligently.",
        "input_kicker": "Stage 1 · Thought Input",
        "input_label": "Your thought",
        "input_placeholder": (
            "Write freely in English or Persian — incomplete, scattered, or "
            "informal thoughts are welcome.\n\n"
            "Example: I want to write a project proposal for a mobile app "
            "that helps students manage deadlines. It should be persuasive "
            "but not too long."
        ),
        "mode_label": "Mode",
        "mode_quick": "Quick (fast, no questions)",
        "mode_deep": "Deep Thinking (asks clarifying questions)",
        "analyze_btn": "Understand my thought",
        "understand_kicker": "Stage 2 · Understanding & Clarification",
        "understood": "What I understood from your thought:",
        "clarify_kicker": "Clarifying questions",
        "ask_label": "Question",
        "answer_label": "Your answer (optional — you may skip)",
        "answer_placeholder": "Type your answer…",
        "ask_btn": "Save answer",
        "skip_btn": "Skip this question",
        "done_clarify": "Generate prompt now",
        "construction_kicker": "Stage 3 · Prompt Construction",
        "construct_btn": "Build the prompt",
        "final_kicker": "Stage 4 · Final Prompt",
        "copy_btn": "Copy Prompt",
        "copied": "Copied!",
        "structure": "Prompt structure",
        "assumptions": "Assumptions & uncertainty",
        "suggestions": "Suggestions to improve",
        "no_storage": (
            "Nothing is stored on disk. Your thought and prompt stay in this "
            "session only. External AI calls happen only if you configure an "
            "Hugging Face token."
        ),
        "ai_mode_note": (
            "AI Mode is not configured. Basic (rule-based) mode is active — "
            "it matches patterns, it does not understand semantics."
        ),
        "ai_mode_configured": "AI Mode via Hugging Face Inference API is available.",
        "empty": "Please enter a thought first.",
        "error": "Something went wrong: {err}",
    },
    "fa": {
        "brand": "XWORAZM | توسعه‌دهنده نرم‌افزار با هوش مصنوعی",
        "title": "ThoughtBridge",
        "tag": "به‌صورت طبیعی فکر کنید. هوشمندانه پرامپت بسازید.",
        "input_kicker": "مرحله ۱ · ورود فکر",
        "input_label": "فکر شما",
        "input_placeholder": (
            "آزاد بنویسید — فکرهای ناقص، پراکنده یا غیررسمی هم قابل "
            "پذیرش است.\n\n"
            "نمونه: می‌خواهم یک پیشنهاد پروژه برای یک اپلیکیشن موبایل "
            "بنویسم که به دانشجویان کمک می‌کند مهلت‌ها را مدیریت کنند. "
            "باید قانع‌کننده باشد اما خیلی طولانی نباشد."
        ),
        "mode_label": "حالت",
        "mode_quick": "سریع (بدون پرسش)",
        "mode_deep": "فکر عمیق (با پرسش‌های توضیحی)",
        "analyze_btn": "فکر من را درک کن",
        "understand_kicker": "مرحله ۲ · درک و پرسش توضیحی",
        "understood": "چه چیزی از فکر شما درک کردم:",
        "clarify_kicker": "پرسش‌های توضیحی",
        "ask_label": "سوال",
        "answer_label": "پاسخ شما (اختیاری — می‌توانید رد کنید)",
        "answer_placeholder": "پاسخ خود را بنویسید…",
        "ask_btn": "ذخیره پاسخ",
        "skip_btn": "رد کردن این سوال",
        "done_clarify": "پرامپت را اکنون بساز",
        "construction_kicker": "مرحله ۳ · ساخت پرامپت",
        "construct_btn": "ساخت پرامپت",
        "final_kicker": "مرحله ۴ · پرامپت نهایی",
        "copy_btn": "کپی پرامپت",
        "copied": "کپی شد!",
        "structure": "ساختار پرامپت",
        "assumptions": "فرض‌ها و عدم‌قطعیت",
        "suggestions": "پیشنهاد برای بهبود",
        "no_storage": (
            "چیز روی دیسک ذخیره نمی‌شود. فکر و پرامپت شما فقط در همین "
            "نشست می‌ماند. فراخوانی خارجی هوش مصنوعی فقط اگر توکن "
            "Hugging Face تنظیم کرده باشید انجام می‌شود."
        ),
        "ai_mode_note": (
            "حالت AI پیکربندی نشده است. حالت پایه (مبنی بر قانون) فعال است — "
            "الگو را می‌یابد، معناً درک نمی‌کند."
        ),
        "ai_mode_configured": "حالت AI از طریق Hugging Face Inference API در دسترس است.",
        "empty": "ابتدا یک فکر وارد کنید.",
        "error": "خطایی رخ داد: {err}",
    },
}


def t(lang: str, key: str) -> str:
    return L.get(lang, L["en"]).get(key, L["en"][key])


# ---------------------------------------------------------------------------
# CSS — dark navy, blue accents
# ---------------------------------------------------------------------------
CSS = """
:root {
  --tb-bg: #0a1120;
  --tb-panel: #111a2e;
  --tb-border: #1e2d4a;
  --tb-text: #e6edf7;
  --tb-muted: #8fa3bf;
  --tb-accent: #3b82f6;
  --tb-accent-2: #38bdf8;
  --tb-success: #22c55e;
}
body, .gradio-container { background: var(--tb-bg) !important; color: var(--tb-text) !important; }
.gradio-container { max-width: 1100px !important; margin: 0 auto !important; }
.gradio-container label, .gradio-container span, .gradio-container div { color: var(--tb-text) !important; }
.tb-header { background: #0b1426; border: 1px solid var(--tb-border); border-radius: 14px; padding: 20px 24px; margin-bottom: 12px; }
.tb-brand { font-size: 13px; letter-spacing: .14em; text-transform: uppercase; color: var(--tb-accent-2); font-weight: 700; }
.tb-title { font-size: 30px; font-weight: 800; color: #f8fbff; margin: 6px 0 2px; letter-spacing: -0.02em; }
.tb-tag { color: var(--tb-muted); font-size: 14px; }
.tb-panel { background: var(--tb-panel); border: 1px solid var(--tb-border); border-radius: 12px; padding: 16px 18px; margin: 8px 0; }
.tb-kicker { color: var(--tb-accent-2); font-size: 11px; letter-spacing: .12em; text-transform: uppercase; font-weight: 700; margin-bottom: 8px; }
.tb-section-title { font-size: 18px; font-weight: 700; color: #f1f6ff; margin: 0 0 10px; }
.tb-muted { color: var(--tb-muted); font-size: 13px; }
.tb-badge { display: inline-block; padding: 2px 10px; border-radius: 99px; font-size: 11px; font-weight: 700; letter-spacing: .04em; background: var(--tb-accent); color: #fff; }
.tb-btn { background: var(--tb-accent) !important; color: #fff !important; font-weight: 700 !important; border-radius: 10px !important; border: none !important; }
.tb-btn:hover { filter: brightness(1.1); }
.tb-btn-ghost { background: transparent !important; color: var(--tb-muted) !important; border: 1px solid var(--tb-border) !important; border-radius: 10px !important; font-weight: 600 !important; }
.tb-btn-ghost:hover { border-color: var(--tb-accent-2) !important; color: var(--tb-accent-2) !important; }
.tb-card { border: 1px solid var(--tb-border); background: #0d1628; border-radius: 10px; padding: 12px 14px; margin-bottom: 10px; }
.tb-card-title { font-weight: 700; font-size: 14px; color: #f1f6ff; margin-bottom: 4px; }
.tb-card-body { font-size: 13px; color: #c7d5ea; line-height: 1.6; white-space: pre-wrap; }
.tb-empty { color: var(--tb-muted); font-size: 13px; }
.tb-disclaimer { margin-top: 10px; font-size: 11px; color: var(--tb-muted); line-height: 1.5; }
.tb-list { margin: 0; padding-inline-start: 20px; color: #c7d5ea; font-size: 13px; line-height: 1.7; }
.tb-list li { margin-bottom: 4px; }
.tb-textarea { background: #0b1426 !important; color: var(--tb-text) !important; border-color: var(--tb-border) !important; }
.tb-output { background: #0b1426 !important; color: var(--tb-text) !important; border-color: var(--tb-border) !important; border-radius: 10px; padding: 14px 16px; font-size: 13px; line-height: 1.7; white-space: pre-wrap; }
.tb-hint { font-size: 12px; color: var(--tb-muted); margin-top: 6px; }
footer { display: none !important; }
.dir-rtl { direction: rtl; text-align: right; }
.dir-ltr { direction: ltr; text-align: left; }
"""


# ---------------------------------------------------------------------------
# Helpers: session <-> dict (gr.State serializable)
# ---------------------------------------------------------------------------
def _intent_to_dict(i: Optional[Intent]) -> Optional[dict]:
    if i is None:
        return None
    return {
        "raw_text": i.raw_text,
        "language": i.language,
        "objective": i.objective,
        "expected_outcome": i.expected_outcome,
        "context": i.context,
        "requirements": list(i.requirements),
        "constraints": list(i.constraints),
        "preferences": list(i.preferences),
        "missing_information": list(i.missing_information),
        "contradictions": list(i.contradictions),
        "confirmed_requirements": list(i.confirmed_requirements),
        "assumed_requirements": list(i.assumed_requirements),
        "is_sufficient": i.is_sufficient,
    }


def _dict_to_intent(d: Optional[dict]) -> Optional[Intent]:
    if not d:
        return None
    return Intent(
        raw_text=d.get("raw_text", ""),
        language=d.get("language", "en"),
        objective=d.get("objective", ""),
        expected_outcome=d.get("expected_outcome", ""),
        context=d.get("context", ""),
        requirements=list(d.get("requirements", [])),
        constraints=list(d.get("constraints", [])),
        preferences=list(d.get("preferences", [])),
        missing_information=list(d.get("missing_information", [])),
        contradictions=list(d.get("contradictions", [])),
        confirmed_requirements=list(d.get("confirmed_requirements", [])),
        assumed_requirements=list(d.get("assumed_requirements", [])),
        is_sufficient=d.get("is_sufficient", False),
    )


def _questions_to_dict(qs: list) -> list:
    return [
        {
            "id": q.id,
            "text": q.text,
            "priority": q.priority,
            "optional": q.optional,
            "answered": q.answered,
            "answer": q.answer or "",
        }
        for q in qs
    ]


def _dict_to_questions(items: list) -> list:
    out: list[Question] = []
    for q in items:
        out.append(
            Question(
                id=q.get("id", ""),
                text=q.get("text", ""),
                priority=q.get("priority", 1),
                optional=q.get("optional", False),
                answered=q.get("answered", False),
                answer=q.get("answer") or None,
            )
        )
    return out


def _state_to_dict(state: SessionState) -> dict:
    return {
        "session_id": state.session_id,
        "mode": state.mode,
        "thought_text": state.thought_text,
        "language": state.language,
        "intent": _intent_to_dict(state.intent),
        "questions": _questions_to_dict(state.questions),
        "current_index": state.current_index,
        "stage": state.stage,
        "generated_prompt": state.generated_prompt,
        "assumptions": list(state.assumptions),
        "improvement_suggestions": list(state.improvement_suggestions),
    }


def _dict_to_state(d: dict) -> SessionState:
    return SessionState(
        session_id=d.get("session_id", ""),
        mode=d.get("mode", Mode.QUICK),
        thought_text=d.get("thought_text", ""),
        language=d.get("language", "en"),
        intent=_dict_to_intent(d.get("intent")),
        questions=_dict_to_questions(d.get("questions", [])),
        current_index=d.get("current_index", 0),
        stage=d.get("stage", Stage.INPUT),
        generated_prompt=d.get("generated_prompt", ""),
        assumptions=list(d.get("assumptions", [])),
        improvement_suggestions=list(d.get("improvement_suggestions", [])),
    )


# ---------------------------------------------------------------------------
# Renderers
# ---------------------------------------------------------------------------
def _render_understanding(intent: Intent, lang: str) -> str:
    tmap = L.get(lang, L["en"])
    lines = []
    if intent.objective:
        lines.append(f"<li><b>Objective:</b> {escape(intent.objective)}</li>")
    if intent.expected_outcome:
        lines.append(
            f"<li><b>Expected outcome:</b> {escape(intent.expected_outcome)}</li>"
        )
    if intent.context:
        lines.append(f"<li><b>Context:</b> {escape(intent.context)}</li>")
    if intent.requirements:
        lines.append(
            "<li><b>Requirements:</b><ul><li>"
            + "</li><li>".join(escape(r) for r in intent.requirements)
            + "</li></ul></li>"
        )
    if intent.constraints:
        lines.append(
            "<li><b>Constraints:</b><ul><li>"
            + "</li><li>".join(escape(c) for c in intent.constraints)
            + "</li></ul></li>"
        )
    if intent.contradictions:
        lines.append(
            "<li><b>⚠ Contradictions:</b><ul><li>"
            + "</li><li>".join(escape(c) for c in intent.contradictions)
            + "</li></ul></li>"
        )
    if intent.missing_information:
        lines.append(
            "<li><b>Missing:</b> "
            + "; ".join(escape(m) for m in intent.missing_information)
            + "</li>"
        )
    if not lines:
        lines.append("<li>No clear structure detected. Add detail.</li>")
    body = "".join(lines)
    dir_attr = ' dir="rtl" class="dir-rtl"' if lang == "fa" else ""
    return (
        f'<div class="tb-panel"{dir_attr}>'
        f'<div class="tb-kicker">{escape(tmap["understood"])}</div>'
        f'<ul class="tb-list">{body}</ul>'
        f"</div>"
    )


def _render_clarify(st: SessionState, lang: str) -> str:
    tmap = L.get(lang, L["en"])
    q = next_unanswered_question(st)
    dir_attr = ' dir="rtl" class="dir-rtl"' if lang == "fa" else ""
    if q is None:
        return (
            f'<div class="tb-panel"{dir_attr}>'
            f'<div class="tb-kicker">{escape(tmap["clarify_kicker"])}</div>'
            f'<div class="tb-empty">No more questions. Ready to generate.</div>'
            f"</div>"
        )
    prog = f"{sum(1 for x in st.questions if x.answered)} / {len(st.questions)} answered"
    return (
        f'<div class="tb-panel"{dir_attr}>'
        f'<div class="tb-kicker">{escape(tmap["clarify_kicker"])}</div>'
        f'<div class="tb-hint">{escape(prog)}</div>'
        f'<div class="tb-card">'
        f'<div class="tb-card-title">{escape(tmap["ask_label"])}</div>'
        f'<div class="tb-card-body">{escape(q.text)}</div>'
        f"</div>"
        f"</div>"
    )


def _render_prompt(st: SessionState, lang: str) -> str:
    if st.intent is None:
        return ""
    plan = compose_prompt(st.intent, st)
    st.generated_prompt = plan.generated_prompt
    st.assumptions = plan.assumptions
    st.improvement_suggestions = plan.improvement_suggestions
    dir_attr = ' dir="rtl" class="dir-rtl"' if lang == "fa" else ""
    return (
        f'<div class="tb-panel"{dir_attr}>'
        f'<div class="tb-kicker">{escape(t(lang, "construction_kicker"))}</div>'
        f'<div class="tb-output">{escape(plan.generated_prompt)}</div>'
        f"</div>"
    )


def _render_final(st: SessionState, lang: str) -> str:
    tmap = L.get(lang, L["en"])
    intent = st.intent
    dir_attr = ' dir="rtl" class="dir-rtl"' if lang == "fa" else ""

    sections = []
    if intent and intent.objective:
        sections.append("<li>Objective — what you want to achieve.</li>")
    if intent and intent.context:
        sections.append("<li>Background — the context behind the request.</li>")
    if intent and (intent.requirements or intent.constraints):
        sections.append(
            "<li>Tasks / Requirements / Constraints — what must be done "
            "and respected.</li>"
        )
    if intent and intent.expected_outcome:
        sections.append("<li>Expected Output — what the result should look like.</li>")
    sections.append(
        "<li>Quality Criteria — concision, no unsupported facts, flag "
        "assumptions.</li>"
    )
    struct_html = "".join(sections)

    assum = list(st.assumptions)
    if intent and intent.missing_information:
        assum.append("Missing: " + "; ".join(intent.missing_information))
    if intent and intent.contradictions:
        assum.append("Contradictions flagged: " + "; ".join(intent.contradictions))
    if assum:
        assum_html = (
            "<ul class='tb-list'>"
            + "".join(f"<li>{escape(a)}</li>" for a in assum)
            + "</ul>"
        )
    else:
        assum_html = "<div class='tb-empty'>None detected.</div>"

    sugg = list(st.improvement_suggestions)
    if sugg:
        sugg_html = (
            "<ul class='tb-list'>"
            + "".join(f"<li>{escape(s)}</li>" for s in sugg)
            + "</ul>"
        )
    else:
        sugg_html = "<div class='tb-empty'>Keep going — the prompt is ready.</div>"

    prompt_box = escape(st.generated_prompt) if st.generated_prompt else ""
    prompt_placeholder = " (generate the prompt first)" if not prompt_box else ""

    return (
        f'<div class="tb-panel"{dir_attr}>'
        f'<div class="tb-kicker">{escape(tmap["final_kicker"])}</div>'
        f'<div class="tb-card">'
        f'<div class="tb-card-title">{escape(tmap["structure"])}</div>'
        f'<ul class="tb-list">{struct_html}</ul></div>'
        f'<div class="tb-card">'
        f'<div class="tb-card-title">{escape(tmap["assumptions"])}</div>'
        f"{assum_html}</div>"
        f'<div class="tb-card">'
        f'<div class="tb-card-title">{escape(tmap["suggestions"])}</div>'
        f"{sugg_html}</div>"
        f'<div class="tb-card"><div class="tb-card-title">Final prompt'
        f"{prompt_placeholder}</div>"
        f'<textarea class="tb-output" readonly rows="10">{prompt_box}</textarea>'
        f"</div>"
        f"</div>"
    )


def _banner(tone: str, text: str) -> str:
    color = {"info": "#3b82f6", "warn": "#f59e0b", "ok": "#22c55e"}.get(tone, "#3b82f6")
    return (
        f'<div class="tb-panel" style="border-left:4px solid {color};">'
        f'<div class="tb-hint">{escape(text)}</div>'
        f"</div>"
    )


# ---------------------------------------------------------------------------
# Callbacks
# ---------------------------------------------------------------------------
def _normalize_mode(mode) -> str:
    """Map a radio label, env value or stray text to Mode.QUICK / Mode.DEEP."""
    text = (mode or "").strip().lower()
    if "deep" in text or "عمیق" in text:
        return Mode.DEEP
    return Mode.QUICK


def _new_session(thought: str, mode: str, state: dict) -> SessionState:
    st = _dict_to_state(state) if state else SessionState()
    lang = detect_language(thought)
    mode = _normalize_mode(mode)
    intent = extract_intent(thought, mode=mode)
    eng = ClarificationEngine(mode=mode)
    questions = eng.build_questions(intent, lang)
    st.session_id = st.session_id or uuid.uuid4().hex
    st.mode = mode
    st.thought_text = thought
    st.language = lang
    st.intent = intent
    st.questions = questions
    st.current_index = 0
    st.generated_prompt = ""
    st.assumptions = []
    st.improvement_suggestions = []
    st.stage = Stage.CLARIFY if questions else Stage.GENERATE
    SESSION_MANAGER.update(st.session_id, st)
    return st


def start_session(thought: str, mode: str, state: dict) -> tuple:
    """Stage 1 -> Stage 2: extract intent, build questions."""
    if not thought or not thought.strip():
        return (
            "",  # understanding
            "",  # clarify
            "",  # answer value (clear)
            "",  # prompt
            "",  # final
            state or {},  # state unchanged
            _banner("warn", t("en", "empty")),
        )
    st = _new_session(thought, mode, state)
    understanding = _render_understanding(st.intent, st.language)
    clarify = _render_clarify(st, st.language)
    banner = _banner(
        "info" if is_ai_mode_available() else "warn",
        t(
            st.language,
            "ai_mode_configured" if is_ai_mode_available() else "ai_mode_note",
        ),
    )
    return (
        understanding,
        clarify,
        "",          # answer_box (empty — user types their answer next)
        "",          # prompt (nothing built yet)
        "",          # final
        _state_to_dict(st),
        banner,
    )


def _advance_after_answer(st: SessionState, lang: str) -> tuple:
    """After an answer is recorded, move to next question or generate.

    Returns (clarify_html, prompt_html, final_html, state_dict, banner).
    """
    eng = ClarificationEngine(mode=st.mode)
    next_q = eng.next_unanswered(st)
    if next_q is None or eng.sufficient(st, st.intent):
        st.stage = Stage.GENERATE
        prompt_html = _render_prompt(st, lang)
        final_html = _render_final(st, lang)
        clarify = ""
        banner = _banner(
            "info" if is_ai_mode_available() else "warn",
            t(
                lang,
                "ai_mode_configured" if is_ai_mode_available() else "ai_mode_note",
            ),
        )
    else:
        clarify = _render_clarify(st, lang)
        prompt_html = ""
        final_html = ""
        banner = ""
    SESSION_MANAGER.update(st.session_id, st)
    return clarify, prompt_html, final_html, _state_to_dict(st), banner


def save_answer(answer: str, state: dict) -> tuple:
    """Record an answer to the current question; advance or generate."""
    st = _dict_to_state(state)
    eng = ClarificationEngine(mode=st.mode)
    eng.record_answer(st, answer)
    clarify, prompt_html, final_html, sdict, banner = _advance_after_answer(
        st, st.language
    )
    # outputs: answer_box, clarify, prompt, final, state, banner
    return "", clarify, prompt_html, final_html, sdict, banner


def skip_question(state: dict) -> tuple:
    st = _dict_to_state(state)
    lang = st.language
    cur = st.current_question()
    if cur is not None and not cur.answered:
        cur.answered = True
        cur.answer = "[skipped]"
    # Advance current index past answered questions.
    while st.current_index < len(st.questions) and st.questions[st.current_index].answered:
        st.current_index += 1
    clarify, prompt_html, final_html, sdict, banner = _advance_after_answer(
        st, lang
    )
    # outputs: clarify, prompt, final, state, banner
    return clarify, prompt_html, final_html, sdict, banner


def construct_prompt(state: dict) -> tuple:
    st = _dict_to_state(state)
    lang = st.language
    if st.intent is None:
        return "", _banner("warn", t(lang, "empty")), _state_to_dict(st)
    st.stage = Stage.GENERATE
    prompt_html = _render_prompt(st, lang)
    final_html = _render_final(st, lang)
    SESSION_MANAGER.update(st.session_id, st)
    return prompt_html, final_html, _state_to_dict(st)


def clear_all() -> tuple:
    empty = ""
    return (
        empty,
        empty,
        empty,
        empty,
        empty,
        empty,
        {},
        _banner("info", "Cleared."),
    )


# ---------------------------------------------------------------------------
# UI
# ---------------------------------------------------------------------------
def build_ui():
    if gr is None:
        raise RuntimeError(
            "Gradio is not installed. Run: pip install -r requirements.txt"
        )

    theme = None
    try:
        theme = gr.themes.Base(primary_hue="blue", neutral_hue="slate")
    except Exception:
        theme = None

    # Gradio 6 moves css/theme from Blocks() to launch(); keep both working.
    _major = 0
    try:
        _major = int(str(getattr(gr, "__version__", "5")).split(".")[0])
    except Exception:
        _major = 5
    _blocks_kwargs = {"title": "ThoughtBridge"}
    if _major < 6:
        _blocks_kwargs["css"] = CSS
        _blocks_kwargs["theme"] = theme

    with gr.Blocks(**_blocks_kwargs) as demo:
        gr.HTML(
            """
            <div class="tb-header">
              <div class="tb-brand">XWORAZM | AI-Assisted Software Developer</div>
              <div class="tb-title">ThoughtBridge</div>
              <div class="tb-tag">Think Naturally. Prompt Intelligently.</div>
            </div>
            """
        )

        state = gr.State({})

        # ---- Stage 1: Input ----
        with gr.Row():
            with gr.Column(scale=3):
                gr.HTML(f'<div class="tb-kicker">{L["en"]["input_kicker"]}</div>')
                thought = gr.Textbox(
                    label=L["en"]["input_label"],
                    placeholder=L["en"]["input_placeholder"],
                    lines=8,
                    elem_classes="tb-textarea",
                )
                mode = gr.Radio(
                    choices=[
                        (L["en"]["mode_quick"], Mode.QUICK),
                        (L["en"]["mode_deep"], Mode.DEEP),
                    ],
                    value=Mode.QUICK,
                    label=L["en"]["mode_label"],
                )
                with gr.Row():
                    analyze_btn = gr.Button(L["en"]["analyze_btn"], elem_classes="tb-btn")
                    clear_btn = gr.Button("Clear / پاک‌کردن", elem_classes="tb-btn-ghost")
                banner_out = gr.HTML(
                    _banner(
                        "info" if is_ai_mode_available() else "warn",
                        L["en"]["ai_mode_configured"]
                        if is_ai_mode_available()
                        else L["en"]["ai_mode_note"],
                    )
                )

        # ---- Stage 2: Understanding & Clarification ----
        with gr.Row():
            with gr.Column(scale=2):
                gr.HTML(
                    f'<div class="tb-kicker">{L["en"]["understand_kicker"]}</div>'
                )
                understanding_out = gr.HTML("")
                clarify_out = gr.HTML("")
                answer_box = gr.Textbox(
                    label=L["en"]["answer_label"],
                    placeholder=L["en"]["answer_placeholder"],
                    lines=2,
                    elem_classes="tb-textarea",
                )
                with gr.Row():
                    ask_btn = gr.Button(L["en"]["ask_btn"], elem_classes="tb-btn")
                    skip_btn = gr.Button(
                        L["en"]["skip_btn"], elem_classes="tb-btn-ghost"
                    )
                    done_btn = gr.Button(
                        L["en"]["done_clarify"], elem_classes="tb-btn-ghost"
                    )

        # ---- Stage 3: Construction ----
        with gr.Row():
            with gr.Column(scale=3):
                gr.HTML(
                    f'<div class="tb-kicker">{L["en"]["construction_kicker"]}</div>'
                )
                construct_btn = gr.Button(
                    L["en"]["construct_btn"], elem_classes="tb-btn"
                )
                prompt_out = gr.HTML("")

        # ---- Stage 4: Final ----
        final_out = gr.HTML("")
        copy_btn = gr.Button(L["en"]["copy_btn"], elem_classes="tb-btn")
        copy_status = gr.Textbox(label="", visible=False)

        gr.HTML(f'<div class="tb-disclaimer">{L["en"]["no_storage"]}</div>')

        # Wire up: each callback must return exactly its output count.
        analyze_btn.click(
            fn=start_session,
            inputs=[thought, mode, state],
            outputs=[
                understanding_out,
                clarify_out,
                answer_box,
                prompt_out,
                final_out,
                state,
                banner_out,
            ],
        )
        ask_btn.click(
            fn=save_answer,
            inputs=[answer_box, state],
            outputs=[
                answer_box,
                clarify_out,
                prompt_out,
                final_out,
                state,
                banner_out,
            ],
        )
        skip_btn.click(
            fn=skip_question,
            inputs=[state],
            outputs=[
                clarify_out,
                prompt_out,
                final_out,
                state,
                banner_out,
            ],
        )
        done_btn.click(
            fn=construct_prompt,
            inputs=[state],
            outputs=[prompt_out, final_out, state],
        )
        construct_btn.click(
            fn=construct_prompt,
            inputs=[state],
            outputs=[prompt_out, final_out, state],
        )
        clear_btn.click(
            fn=clear_all,
            inputs=[],
            outputs=[
                thought,
                understanding_out,
                clarify_out,
                answer_box,
                prompt_out,
                final_out,
                state,
                banner_out,
            ],
        )
        copy_btn.click(
            fn=None,
            inputs=[],
            outputs=[copy_status],
            js="""
            () => {
              const ta = document.querySelector('textarea.tb-output');
              if (!ta || !ta.value) return 'Nothing to copy yet.';
              try { navigator.clipboard.writeText(ta.value); } catch (e) {}
              return 'Copied!';
            }
            """,
        )

    return demo


def run_cli() -> None:
    print("ThoughtBridge — Think Naturally. Prompt Intelligently.")
    print("Gradio is not installed; running the CLI fallback.")
    print("Install Gradio with: pip install -r requirements.txt\n")
    text = sys.stdin.read() if not sys.stdin.isatty() else input("Thought> ")
    mode = _normalize_mode(get_mode())
    intent = extract_intent(text, mode=mode)
    eng = ClarificationEngine(mode=mode)
    questions = eng.build_questions(intent, intent.language)
    print(
        json.dumps(
            {
                "language": intent.language,
                "objective": intent.objective,
                "expected_outcome": intent.expected_outcome,
                "context": intent.context,
                "requirements": intent.requirements,
                "constraints": intent.constraints,
                "missing": intent.missing_information,
                "contradictions": intent.contradictions,
                "questions": [q.text for q in questions],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    plan = compose_prompt(
        intent,
        SessionState(thought_text=text, language=intent.language),
    )
    print("\n--- GENERATED PROMPT ---\n")
    print(plan.generated_prompt)


def main() -> None:
    if gr is None:
        run_cli()
        return
    demo = build_ui()
    port = int(os.environ.get("PORT", "7860"))
    launch_kwargs = {"server_name": "0.0.0.0", "server_port": port}
    # Gradio 6 expects css/theme at launch time.
    try:
        if int(str(getattr(gr, "__version__", "5")).split(".")[0]) >= 6:
            launch_kwargs["css"] = CSS
            try:
                launch_kwargs["theme"] = gr.themes.Base(
                    primary_hue="blue", neutral_hue="slate"
                )
            except Exception:
                pass
    except Exception:
        pass
    demo.launch(**launch_kwargs)


if __name__ == "__main__":
    main()
