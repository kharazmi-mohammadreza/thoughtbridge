"""Conservative prompt composer (Basic Mode).

Builds a structured prompt from the collected Intent + answers. Only sections
that are actually supported by collected information are included. Never
invents facts, requirements, or personal preferences. Flags any remaining
uncertainty explicitly.
"""

from __future__ import annotations

from typing import List

from ..models import Intent, SessionState, PromptPlan


def _bullets(items: List[str]) -> str:
    return "\n- " + "\n- ".join(i.strip() for i in items if i.strip())


def _imperative(objective: str) -> str:
    """Turn a first-person objective into a neutral task line."""
    if not objective:
        return ""
    low = objective.lower()
    for prefix in ("i want to ", "i need to ", "i would like to ", "i'd like to "):
        if low.startswith(prefix):
            return objective[len(prefix):].strip().capitalize()
    return objective.strip()


def compose_prompt(intent: Intent, session: SessionState) -> PromptPlan:
    """Compose the final structured prompt.

    Sections are included only when there is real content for them.
    Unanswered gaps are listed as assumptions / uncertainty, not invented.
    """
    lang = intent.language or session.language or "en"

    # --- Role -----------------------------------------------------------
    if lang == "fa":
        role_body = "You are a helpful assistant who writes clearly in Persian."
    else:
        role_body = "You are a helpful assistant who writes clearly and directly."

    # --- Objective ------------------------------------------------------
    objective_body = intent.objective or "The user did not state a clear primary objective."

    # --- Background (only if distinct from the objective) --------------
    background_body = ""
    if intent.context and intent.context.strip() != intent.objective.strip():
        background_body = intent.context

    # --- Tasks (derived imperative, not a copy of requirements) ---------
    task_body = _imperative(intent.objective)
    if not task_body:
        task_body = ""

    # --- Requirements / Constraints -------------------------------------
    requirements_body = _bullets(intent.requirements) if intent.requirements else ""
    constraints_body = _bullets(intent.constraints) if intent.constraints else ""

    # --- Expected output format -----------------------------------------
    output_body = intent.expected_outcome or (
        "The user did not specify an expected output format."
    )

    # --- Quality criteria -----------------------------------------------
    quality_body = (
        "1. Answer only what was asked; do not add unsupported facts.\n"
        "2. Be concise and direct.\n"
        "3. Flag any assumptions you make."
    )

    # --- Assumptions / uncertainty --------------------------------------
    assumptions: List[str] = []
    assumptions.extend(intent.contradictions)
    if intent.missing_information:
        assumptions.append(
            "The following information was not provided: "
            + "; ".join(intent.missing_information)
        )
    assumptions.extend(session.assumptions)

    # --- Build the portable prompt --------------------------------------
    parts: List[str] = []
    parts.append("### Role\n" + role_body)
    parts.append("### Objective\n" + objective_body)
    if background_body:
        parts.append("### Background\n" + background_body)
    if task_body:
        parts.append("### Tasks\n" + task_body)
    if requirements_body:
        parts.append("### Requirements" + requirements_body)
    if constraints_body:
        parts.append("### Constraints" + constraints_body)
    parts.append("### Expected Output\n" + output_body)
    parts.append("### Quality Criteria\n" + quality_body)

    generated = "\n\n".join(parts)

    if assumptions:
        generated += (
            "\n\n---\n### Assumptions & Uncertainty\n"
            + "\n".join(f"- {a}" for a in assumptions)
        )

    suggestions: List[str] = []
    if intent.missing_information:
        suggestions.append(
            "Provide the missing items above for a tighter, more specific prompt."
        )
    if intent.contradictions:
        suggestions.append(
            "Resolve the contradictions noted above before sending to a model."
        )
    if not intent.requirements:
        suggestions.append(
            "Add concrete requirements so the output matches your needs exactly."
        )
    if not suggestions:
        suggestions.append("The prompt is ready to use as-is.")

    plan = PromptPlan(
        sections={
            "role": bool(role_body),
            "objective": True,
            "background": bool(background_body),
            "tasks": bool(task_body),
            "requirements": bool(requirements_body),
            "constraints": bool(constraints_body),
            "expected_output": True,
            "quality_criteria": True,
        },
        generated_prompt=generated,
        assumptions=assumptions,
        improvement_suggestions=suggestions,
    )
    return plan
