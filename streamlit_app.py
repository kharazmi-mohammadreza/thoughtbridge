"""ThoughtBridge — Streamlit edition.

Think Naturally. Prompt Intelligently.

Streamlit Community Cloud ready. Uses the same deterministic core
(`thoughtbridge`) as the Gradio app: intent extraction, one-question-at-a-time
clarification, and conservative prompt composition. Two modes (Quick / Deep)
and Basic (default) / AI (optional, requires an HF token in the env).

All credentials are read from environment variables only. Nothing is stored.
"""

from __future__ import annotations

import os
import sys
import uuid
from html import escape

import streamlit as st
import streamlit.components.v1 as components

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from thoughtbridge import (
    Intent,
    Mode,
    SessionState,
    Stage,
    ClarificationEngine,
    compose_prompt,
    detect_language,
    extract_intent,
    is_ai_mode_available,
    next_unanswered_question,
)

# ---------------------------------------------------------------------------
# Bilingual labels (English + Persian/RTL)
# ---------------------------------------------------------------------------
L = {
    "en": {
        "title": "ThoughtBridge",
        "tagline": "Think Naturally. Prompt Intelligently.",
        "brand": "XWORAZM | AI-Assisted Software Developer",
        "input_label": "Your scattered thoughts",
        "input_placeholder": "Write freely — no template needed. EN or FA.",
        "analyze_btn": "Understand my thoughts",
        "understand_kicker": "Intent understood",
        "clarify_kicker": "One quick question",
        "ask_label": "Your answer",
        "answer_placeholder": "Answer the question, or skip it.",
        "ask_btn": "Save answer",
        "skip_btn": "Skip this",
        "done_clarify": "Generate prompt now",
        "construction_kicker": "Structured prompt",
        "construct_btn": "Build the prompt",
        "final_kicker": "Final prompt",
        "structure": "What the prompt will cover",
        "assumptions": "Assumptions & uncertainty",
        "suggestions": "Suggestions to improve",
        "copy_prompt": "Copy prompt",
        "copied": "Copied!",
        "empty": "Please write a few words first.",
        "ai_mode_configured": "AI Mode: Hugging Face model ready (from env).",
        "ai_mode_note": "Basic Mode (deterministic). No model configured.",
        "mode_label": "Depth",
        "mode_quick": "Quick",
        "mode_deep": "Deep thinking",
        "clear": "Reset",
        "progress": "answered",
        "no_questions": "No more questions — ready to generate.",
        "stage_understand": "Understanding",
        "stage_clarify": "Clarifying",
        "stage_generate": "Generating",
    },
    "fa": {
        "title": "ThoughtBridge",
        "tagline": "فکرت رو طبیعی بفرما، پرامپتش هوشمندانه بساز.",
        "brand": "XWORAZM | AI-Assisted Software Developer",
        "input_label": "افکار پراکندهٔ شما",
        "input_placeholder": "آزاد بنویسید — قالب لازم نیست. فارسی یا انگلیسی.",
        "analyze_btn": "افکارم را درک کن",
        "understand_kicker": "نیت درک شد",
        "clarify_kicker": "یک سؤال کوتاه",
        "ask_label": "پاسخ شما",
        "answer_placeholder": "پاسخ سؤال را بنویسید یا رد کنید.",
        "ask_btn": "ذخیرهٔ پاسخ",
        "skip_btn": "رد کردن",
        "done_clarify": "حالا بساز",
        "construction_kicker": "پرامپت ساختاریافته",
        "construct_btn": "ساخت پرامپت",
        "final_kicker": "پرامپت نهایی",
        "structure": "پوشش پرامپت",
        "assumptions": "فرض‌ها و ابهامات",
        "suggestions": "پیشنهاد برای بهتر کردن",
        "copy_prompt": "کپی پرامپت",
        "copied": "کپی شد",
        "empty": "لطفاً ابتدا چند کلمه بنویسید.",
        "ai_mode_configured": "حالت هوش مصنوعی: مدل هاگینگ‌فیس آماده است (از متغیر محیطی).",
        "ai_mode_note": "حالت پایه (قطعی). مدل پیکربندی نشده.",
        "mode_label": "عمق",
        "mode_quick": "سریع",
        "mode_deep": "تفکر عمیق",
        "clear": "پاک‌کردن",
        "progress": "پاسخ‌داده",
        "no_questions": "سؤال دیگر نیست — آمادهٔ ساخت است.",
        "stage_understand": "درک",
        "stage_clarify": "شفاف‌سازی",
        "stage_generate": "ساخت",
    },
}

CSS = """
<style>
  html, body, [class*="css"] {
    background: #050814;
    color: #e2e8f0;
    font-family: "Segoe UI", Tahoma, "Vazirmatn", "Noto Sans", sans-serif;
  }
  .stApp { background: #050814; }
  .stApp header, .stApp * { color: #e2e8f0; }
  .stApp .stMarkdown, .stApp h1, .stApp h2, .stApp h3 {
    background: transparent;
    color: #e2e8f0;
  }
  .stApp .stButton button {
    background: #3b82f6;
    color: #fff;
    border-radius: 10px;
  }
  .stApp .stButton button:hover { background: #2563eb; }
  .stApp blockquote, .stApp section[data-testid="stSidebar"] {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 14px;
  }
  .stApp .stTextArea textarea {
    background: #0b1120;
    color: #e2e8f0;
    border: 1px solid rgba(255,255,255,0.12);
    border-radius: 12px;
  }
  .dir-rtl { direction: rtl; text-align: right; }
</style>
"""


def t(lang: str, key: str) -> str:
    return L.get(lang, L["en"]).get(key, key)


def _dir_attr(lang: str) -> str:
    return ' dir="rtl" class="dir-rtl"' if lang == "fa" else ""


# ---------------------------------------------------------------------------
# Streamlit session <-> ThoughtBridge SessionState
# ---------------------------------------------------------------------------
def _reset():
    st.session_state.pop("st", None)


def _new_session(thought: str, mode: str):
    lang = detect_language(thought)
    intent = extract_intent(thought, mode=mode)
    eng = ClarificationEngine(mode=mode)
    questions = eng.build_questions(intent, lang)
    session = SessionState(
        session_id=uuid.uuid4().hex,
        mode=mode,
        thought_text=thought,
        language=lang,
        intent=intent,
        questions=questions,
        current_index=0,
        stage=Stage.CLARIFY if questions else Stage.GENERATE,
    )
    st.session_state["st"] = session
    st.session_state.pop("answer", None)
    return session


def _advance(session: SessionState):
    """After an answer is recorded: move to next question or generate."""
    eng = ClarificationEngine(mode=session.mode)
    next_q = eng.next_unanswered(session)
    if next_q is None or eng.sufficient(session, session.intent):
        session.stage = Stage.GENERATE
    st.session_state["st"] = session
    st.session_state.pop("answer", None)
    return session


def _copy_button(text: str, label: str, done_label: str):
    esc = escape(text)
    components.html(
        f"""
        <div style="display:flex;gap:10px;align-items:flex-start">
          <textarea id="tb-copy" style="flex:1" rows="8" readonly>{esc}</textarea>
        </div>
        <script>
          (function(){{
            var b = document.getElementById('tb-copybtn');
            var t = document.getElementById('tb-copy');
            if(b && t){{
              b.addEventListener('click', function(){{
                t.focus(); t.select();
                try {{ document.execCommand('copy'); }} catch(e) {{}}
                b.textContent = '{done_label}';
                setTimeout(function(){{ b.textContent = '{label}'; }}, 1500);
              }});
            }}
          }})();
        </script>
        """,
        height=140,
    )
    components.html(
        f'<button id="tb-copybtn" style="background:#3b82f6;color:#fff;'
        f'border:none;border-radius:10px;padding:8px 18px;cursor:pointer;">'
        f"{label}</button>",
        height=36,
    )


# ---------------------------------------------------------------------------
# Page
# ---------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(page_title="ThoughtBridge", page_icon="🌉", layout="wide")
    st.markdown(CSS, unsafe_allow_html=True)

    ai_ok = is_ai_mode_available()
    ai_banner = (
        t("en", "ai_mode_configured") if ai_ok else t("en", "ai_mode_note")
    )

    st.session_state.setdefault("st", None)
    st.session_state.setdefault("answer", "")

    lang = "en"
    if st.session_state["st"] is not None:
        lang = st.session_state["st"].language

    # Header
    h = f"""
    <div style="border-bottom:1px solid rgba(255,255,255,.1);padding-bottom:14px;margin-bottom:8px;">
      <div style="font-size:13px;letter-spacing:.04em;color:#94a3b8;">{L["en"]["brand"]}</div>
      <div style="font-size:30px;font-weight:800;">🌉 ThoughtBridge</div>
      <div style="font-size:15px;color:#94a3b8;">{L["en"]["tagline"]}</div>
    </div>
    """
    st.markdown(h, unsafe_allow_html=True)

    st.info(ai_banner)

    # Sidebar: mode + reset
    with st.sidebar:
        st.header("Controls / کنترل")
        mode_choice = st.radio(
            t(lang, "mode_label"),
            [Mode.QUICK, Mode.DEEP],
            index=0 if (st.session_state.get("st") is None
                        or st.session_state["st"].mode == Mode.QUICK) else 1,
            format_func=lambda m: t(lang, "mode_quick" if m == Mode.QUICK else "mode_deep"),
        )
        if st.button(t(lang, "clear")):
            _reset()
            st.rerun()

    session = st.session_state["st"]
    mode = mode_choice

    # ---------------- Stage 1: Input ----------------
    if session is None:
        thought = st.session_state.get("thought", "")
        thought_box = st.text_area(
            t(lang, "input_label"),
            value=thought,
            placeholder=t(lang, "input_placeholder"),
            height=160,
            key="thought",
        )
        col_a, col_b = st.columns([1, 3])
        if col_a.button(t(lang, "analyze_btn"), type="primary"):
            if not thought_box or not thought_box.strip():
                st.warning(t(lang, "empty"))
            else:
                _new_session(thought_box, mode)
                st.rerun()

        st.caption(
            "Tip: Quick mode asks at most one question; Deep asks a short "
            "sequence. Your answers are kept only in this browser session."
        )
        return

    # ---------------- Stages 2 & 3 ----------------
    # 2. Understanding
    if session.intent is not None:
        i = session.intent
        panels = []
        panels.append(
            f'<div class="tb-card" {_dir_attr(lang)} style="margin-bottom:10px;">'
            f'<b>✓ {t(lang, "understand_kicker")}</b><br><br>'
        )
        if i.objective:
            panels.append(f"<li><b>Objective:</b> {escape(i.objective)}</li>")
        if i.expected_outcome:
            panels.append(f"<li><b>Expected outcome:</b> {escape(i.expected_outcome)}</li>")
        if i.context:
            panels.append(f"<li><b>Context:</b> {escape(i.context)}</li>")
        if i.requirements:
            panels.append("<li><b>Requirements:</b><ul>"
                         + "<li>" + "</li><li>".join(escape(r) for r in i.requirements) + "</li></ul></li>")
        if i.constraints:
            panels.append("<li><b>Constraints:</b><ul>"
                         + "<li>" + "</li><li>".join(escape(c) for c in i.constraints) + "</li></ul></li>")
        if i.contradictions:
            panels.append("<li><b>⚠ Contradictions:</b><ul>"
                         + "<li>" + "</li><li>".join(escape(c) for c in i.contradictions) + "</li></ul></li>")
        if i.missing_information:
            panels.append("<li><b>Missing:</b> " + "; ".join(escape(m) for m in i.missing_information) + "</li>")
        if not any((i.objective, i.expected_outcome, i.context, i.requirements,
                    i.constraints)):
            panels.append("<li>No clear structure detected. Add detail.</li>")
        panels.append("</div>")
        st.markdown(
            '<ul style="list-style:none;padding:0;">' + "".join(panels) + "</ul>",
            unsafe_allow_html=True,
        )

    # 3. Clarification (only if questions remain)
    eng = ClarificationEngine(mode=session.mode)
    next_q = eng.next_unanswered(session)
    if session.stage == Stage.CLARIFY and next_q is not None:
        answered = sum(1 for q in session.questions if q.answered)
        st.caption(
            f"Question {answered + 1} / {len(session.questions)}  ·  "
            f"Mode: {session.mode}"
        )
        st.markdown(
            f"<div {_dir_attr(lang)}><b>{t(lang, 'clarify_kicker')}:</b> "
            f"{escape(next_q.text)}</div>",
            unsafe_allow_html=True,
        )
        answer = st.text_input(
            t(lang, "ask_label"),
            value=st.session_state.get("answer", ""),
            placeholder=t(lang, "answer_placeholder"),
        )
        b1, b2, b3 = st.columns(3)
        if b1.button(t(lang, "ask_btn"), type="primary"):
            eng.record_answer(session, answer)
            _advance(session)
            st.rerun()
        if b2.button(t(lang, "skip_btn")):
            cur = session.current_question()
            if cur is not None and not cur.answered:
                cur.answered = True
                cur.answer = "[skipped]"
            while session.current_index < len(session.questions) and session.questions[session.current_index].answered:
                session.current_index += 1
            _advance(session)
            st.rerun()
        if b3.button(t(lang, "done_clarify")):
            session.stage = Stage.GENERATE
            _advance(session)
            st.rerun()
        st.session_state["answer"] = answer
        st.divider()
        return

    # 4. Final: structured prompt
    if session.stage in (Stage.GENERATE, Stage.DONE):
        if session.intent is None:
            st.warning(t(lang, "empty"))
            return
        if session.stage == Stage.GENERATE:
            plan = compose_prompt(session.intent, session)
            session.generated_prompt = plan.generated_prompt
            session.assumptions = plan.assumptions
            session.improvement_suggestions = plan.improvement_suggestions
            session.stage = Stage.DONE

        st.markdown(f"<div {_dir_attr(lang)}><b>★ {t(lang, 'final_kicker')}</b></div>",
                    unsafe_allow_html=True)

        # Structure summary
        intent = session.intent
        st.subheader(t(lang, "structure"))
        lines = []
        if intent and intent.objective:
            lines.append("Objective — what you want to achieve.")
        if intent and intent.context:
            lines.append("Background — the context behind the request.")
        if intent and (intent.requirements or intent.constraints):
            lines.append("Tasks / Requirements / Constraints.")
        if intent and intent.expected_outcome:
            lines.append("Expected Output — what the result should look like.")
        lines.append("Quality Criteria — concision, no unsupported facts, flag assumptions.")
        for ln in lines:
            st.markdown(f"- {ln}")

        st.subheader(t(lang, "assumptions"))
        assum = list(session.assumptions)
        if intent and intent.missing_information:
            assum.append("Missing: " + "; ".join(intent.missing_information))
        if intent and intent.contradictions:
            assum.append("Contradictions flagged: " + "; ".join(intent.contradictions))
        if assum:
            for a in assum:
                st.markdown(f"- {a}")
        else:
            st.caption("None detected.")

        st.subheader(t(lang, "suggestions"))
        sugg = list(session.improvement_suggestions)
        if sugg:
            for s_ in sugg:
                st.markdown(f"- {s_}")
        else:
            st.caption("The prompt is ready to use as-is.")

        st.subheader(t(lang, "construction_kicker"))
        _copy_button(session.generated_prompt or "", t(lang, "copy_prompt"), t(lang, "copied"))

        st.divider()
        st.caption(
            "Copy the final prompt above into any LLM provider. It is "
            "portable, conservative, and flags its assumptions."
        )
        return

    # fallback
    st.caption(t(lang, "no_questions"))


if __name__ == "__main__":
    main()
