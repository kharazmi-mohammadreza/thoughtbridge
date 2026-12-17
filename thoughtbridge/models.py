"""Core data models for ThoughtBridge.

Plain dataclasses — no persistence, no external dependencies.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, List


class Stage:
    INPUT = "input"
    CLARIFY = "clarify"
    GENERATE = "generate"
    DONE = "done"


class Mode:
    QUICK = "quick"
    DEEP = "deep"


@dataclass
class Intent:
    """Extracted understanding of what the user wants."""

    raw_text: str = ""
    language: str = "en"  # 'en' or 'fa'

    # Confirmed (user-said) vs assumed (inferred).
    objective: str = ""
    expected_outcome: str = ""
    context: str = ""
    requirements: List[str] = field(default_factory=list)
    constraints: List[str] = field(default_factory=list)
    preferences: List[str] = field(default_factory=list)

    missing_information: List[str] = field(default_factory=list)
    contradictions: List[str] = field(default_factory=list)

    confirmed_requirements: List[str] = field(default_factory=list)
    assumed_requirements: List[str] = field(default_factory=list)

    is_sufficient: bool = False


@dataclass
class Question:
    """A clarifying question to ask the user."""

    id: str
    text: str
    priority: int = 1  # higher = ask first
    optional: bool = False
    answered: bool = False
    answer: Optional[str] = None


@dataclass
class SessionState:
    """Per-session in-memory state. Never persisted to disk."""

    session_id: str = ""
    mode: str = Mode.QUICK

    thought_text: str = ""
    language: str = "en"

    intent: Optional[Intent] = None
    questions: List[Question] = field(default_factory=list)
    current_index: int = 0

    stage: str = Stage.INPUT
    generated_prompt: str = ""
    assumptions: List[str] = field(default_factory=list)
    improvement_suggestions: List[str] = field(default_factory=list)

    def current_question(self) -> Optional[Question]:
        if 0 <= self.current_index < len(self.questions):
            return self.questions[self.current_index]
        return None

    def completed_questions(self) -> List[Question]:
        return [q for q in self.questions if q.answered]


@dataclass
class PromptPlan:
    """Result of prompt composition."""

    sections: dict = field(default_factory=dict)
    generated_prompt: str = ""
    assumptions: List[str] = field(default_factory=list)
    improvement_suggestions: List[str] = field(default_factory=list)
