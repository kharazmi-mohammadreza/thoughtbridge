"""Clarification engine (Basic Mode).

Decides whether clarification is needed, generates prioritized conversational
follow-up questions (one at a time), supports skip, and remembers answers
within the session. Stops when sufficient information exists.
"""

from __future__ import annotations

from typing import List, Optional

from ..models import SessionState, Question, Intent, Stage, Mode


# Template questions (English and Persian). Keyed by the missing item they address.
QUESTIONS_EN = {
    "primary objective": (
        "What is the main thing you want to achieve?",
        "objective",
        False,
    ),
    "expected outcome / what good looks like": (
        "What should the final result look like?",
        "outcome",
        False,
    ),
    "context / background": (
        "Can you share the background or context for this request?",
        "context",
        True,
    ),
    "specific requirements or constraints": (
        "Are there any must-have requirements or limits I should know about?",
        "requirements",
        False,
    ),
}

QUESTIONS_FA = {
    "primary objective": (
        "هدف اصلی شما چیست؟",
        "objective",
        False,
    ),
    "expected outcome / what good looks like": (
        "نتیجه نهایی چه شکل داشته باشد؟",
        "outcome",
        False,
    ),
    "context / background": (
        "آیا می‌توانید زمینه و پس‌زمینه این درخواست را توضیح دهید؟",
        "context",
        True,
    ),
    "specific requirements or constraints": (
        "آیا الزامات ضروری یا محدودیت‌هایی وجود دارد که باید بدانم؟",
        "requirements",
        False,
    ),
}


class ClarificationEngine:
    """Builds and manages the clarification question queue for a session."""

    def __init__(self, mode: str = Mode.QUICK) -> None:
        self.mode = mode
        self._counter = 0

    def _next_id(self) -> str:
        self._counter += 1
        return f"q{self._counter}"

    def build_questions(self, intent: Intent, language: str) -> List[Question]:
        """Return prioritized questions for missing information.

        In QUICK mode we return only non-optional high-impact questions.
        In DEEP mode we include optional context questions too.
        """
        qs: List[Question] = []
        pool = QUESTIONS_FA if language == "fa" else QUESTIONS_EN

        for missing in intent.missing_information:
            entry = pool.get(missing)
            if not entry:
                continue
            text, key, optional = entry
            qs.append(
                Question(
                    id=self._next_id(),
                    text=text,
                    priority=1 if not optional else 0,
                    optional=optional,
                )
            )

        # Sort by priority desc (non-optional first).
        qs.sort(key=lambda q: -q.priority)

        if self.mode == Mode.QUICK:
            # Only ask the single most important non-optional question.
            qs = [q for q in qs if not q.optional][:1]

        return qs

    def record_answer(self, session: SessionState, answer: str) -> None:
        """Record the user's answer to the current question."""
        current = session.current_question()
        if current is None:
            return
        current.answered = True
        current.answer = answer.strip()

    def next_unanswered(self, session: SessionState) -> Optional[Question]:
        """Return the next not-yet-answered question, or None."""
        for q in session.questions:
            if not q.answered:
                return q
        return None

    def sufficient(self, session: SessionState, intent: Intent) -> bool:
        """True when clarification can stop."""
        if session.mode == Mode.QUICK:
            # In quick mode, stop after the first question is answered (or none needed).
            answered = sum(1 for q in session.questions if q.answered)
            return answered >= 1 or intent.is_sufficient
        # Deep mode: stop when all non-optional questions answered.
        non_opt = [q for q in session.questions if not q.optional]
        if not non_opt:
            return True
        return all(q.answered for q in non_opt)


def next_unanswered_question(session: SessionState) -> Optional[Question]:
    """Convenience: return the session's next unanswered question."""
    for q in session.questions:
        if not q.answered:
            return q
    return None
