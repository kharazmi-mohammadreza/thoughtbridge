"""Prompt templates for AI Mode (Hugging Face Inference).

Kept separate from the transport adapter so the wording can be reviewed,
tested and reused by other providers without touching HTTP code. Every
template states the same hard rule: do not invent facts.
"""

from __future__ import annotations

from typing import List

NO_INVENTION = "Do not invent facts, requirements or preferences."


def intent_extraction_prompt(text: str, language: str) -> str:
    return (
        "You extract intent from a user's scattered thought. "
        "Return JSON with keys: objective, expected_outcome, context, "
        "requirements, constraints, preferences, missing_information, contradictions. "
        f"{NO_INVENTION} Language: {language}\n\nUser text:\n{text}"
    )


def clarification_prompt(text: str, language: str) -> str:
    return (
        "Given this user request, generate 1-3 focused clarifying questions "
        "to ask next (one at a time is fine). Prioritize what changes the result most. "
        f"{NO_INVENTION} Language: {language}\n\nUser text:\n{text}"
    )


def composition_prompt(text: str, answers: List[str], language: str) -> str:
    answers_block = "\n".join(f"- {a}" for a in answers) if answers else "(none yet)"
    return (
        "Write a ready-to-use structured prompt from the user's thought and answers. "
        "Include only relevant sections: Role, Objective, Background, Tasks, "
        "Requirements, Constraints, Expected Output, Quality Criteria. "
        f"{NO_INVENTION} Language: {language}\n\n"
        f"User thought:\n{text}\n\nAnswers:\n{answers_block}"
    )
