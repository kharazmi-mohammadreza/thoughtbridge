"""ThoughtBridge — Think Naturally. Prompt Intelligently.

Public API for the ThoughtBridge prompt-building pipeline.
All entry points live here. No external API calls are made by default;
the basic pipeline is pure rule-based Python.
"""

from __future__ import annotations

from .models import (
    Intent,
    PromptPlan,
    Question,
    SessionState,
    Stage,
    Mode,
)
from .config import (
    get_mode,
    get_hf_settings,
    is_ai_mode_available,
    detect_language,
    LANG_PERSIAN_RE,
)
from .session import SESSION_MANAGER, SessionManager
from .basic.extract import extract_intent
from .basic.clarify import ClarificationEngine, next_unanswered_question
from .basic.compose import compose_prompt

__all__ = [
    "Intent",
    "PromptPlan",
    "Question",
    "SessionState",
    "Stage",
    "Mode",
    "get_mode",
    "get_hf_settings",
    "is_ai_mode_available",
    "detect_language",
    "LANG_PERSIAN_RE",
    "SESSION_MANAGER",
    "SessionManager",
    "extract_intent",
    "ClarificationEngine",
    "next_unanswered_question",
    "compose_prompt",
]
