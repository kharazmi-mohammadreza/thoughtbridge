"""Rule-based intent extraction (Basic Mode).

This is deterministic Python with keyword/pattern heuristics. It does NOT
genuinely understand semantics — it matches common signal words in English
and Persian. Results are conservative and flagged as confirmed vs assumed.
"""

from __future__ import annotations

import re
from typing import List

from ..config import detect_language
from ..models import Intent, Mode

# --- English signal words -------------------------------------------------
EN_OBJECTIVE_WORDS = [
    "want to", "need to", "goal", "objective", "aim to", "trying to",
    "help me", "create", "write", "build", "make", "design", "plan",
]
EN_OUTCOME_WORDS = [
    "so that", "result", "outcome", "get", "receive", "produce",
    "deliver", "end up with", "in order to",
]
EN_REQUIREMENT_WORDS = [
    "must", "should", "need", "require", "has to", "important", "essential",
    "critical", "key requirement", "audience", "target audience", "for readers",
]
EN_CONSTRAINT_WORDS = [
    "limit", "no more than", "maximum", "minimum", "under", "below",
    "only", "not", "cannot", "can't", "without", "excluding",
]
EN_CONTEXT_WORDS = [
    "because", "since", "background", "context", "given that", "as",
    "i am", "i'm", "we are", "working on", "project",
]

# --- Persian signal words (kept minimal to avoid false matches) -----------
FA_OBJECTIVE_WORDS = [
    "می‌خواهم", "میخواهم", "نیاز دارم", "هدفم", "منظورم", "کمک کنید",
    "ایجاد کن", "بنویس", "طراحی کن", "برنامه‌ریزی کن",
]
FA_REQUIREMENT_WORDS = [
    "باید", "نیاز است", "ضروری", "مهم",
]
FA_CONSTRAINT_WORDS = [
    "بدون", "محدود", "حداکثر", "حداقل", "فقط", "نکند", "نکنیم", "حذف",
]
FA_CONTEXT_WORDS = [
    "زیرا", "چون", "زمینه", "پیشینه", "پروژه",
]

# Sentence splitter: split on sentence-ending punctuation followed by space.
_SENTENCE_SPLIT = re.compile(r"(?<=[.!?])\s+|(?<=[.!?])\n+")


def _split_sentences(text: str) -> List[str]:
    return [p.strip() for p in _SENTENCE_SPLIT.split(text or "") if p.strip()]


def _matches(text: str, word: str) -> bool:
    """Whole-word match for ASCII keywords; substring for non-ASCII (Persian).

    Using word boundaries prevents false positives like 'as' inside
    'persuasive'.
    """
    if not word:
        return False
    if word.isascii():
        pattern = r"(?<![A-Za-z])" + re.escape(word) + r"(?![A-Za-z])"
        return re.search(pattern, text, re.IGNORECASE) is not None
    return word in text


def _contains_any(text: str, words: List[str]) -> bool:
    return any(_matches(text, w) for w in words)


def _extract_bucket(sentences: List[str], words: List[str]) -> List[str]:
    out: List[str] = []
    for s in sentences:
        if _contains_any(s, words):
            out.append(s)
    return out


def _detect_contradictions(sentences: List[str]) -> List[str]:
    """Very conservative: flag pairs where one negates a similar positive."""
    contradictions: List[str] = []
    negations = ["not", "no", "never", "cannot", "can't", "نمی‌کنم", "نکنیم", "بدون", "حذف"]
    for i, a in enumerate(sentences):
        for b in sentences[i + 1:]:
            a_neg = _contains_any(a, negations)
            b_neg = _contains_any(b, negations)
            if a_neg != b_neg:
                ta = set(re.findall(r"[a-zA-Z]{4,}|[آ-ی]{4,}", (a or "").lower()))
                tb = set(re.findall(r"[a-zA-Z]{4,}|[آ-ی]{4,}", (b or "").lower()))
                if ta & tb:
                    contradictions.append(
                        f"Possible conflict: {a[:80]}… vs {b[:80]}…"
                    )
                    break
    return contradictions[:3]


def _detect_missing(intent: Intent) -> List[str]:
    missing: List[str] = []
    if not intent.objective:
        missing.append("primary objective")
    if not intent.expected_outcome:
        missing.append("expected outcome / what good looks like")
    if not intent.context:
        missing.append("context / background")
    if not intent.requirements and not intent.constraints:
        missing.append("specific requirements or constraints")
    return missing


def extract_intent(text: str, mode: str = Mode.QUICK) -> Intent:
    """Extract an Intent from free text using rules only.

    Returns confirmed requirements (explicitly stated) separate from
    assumed requirements (inferred heuristically, marked as assumptions).
    """
    text = (text or "").strip()
    lang = detect_language(text)
    sentences = _split_sentences(text)

    objective_words = FA_OBJECTIVE_WORDS if lang == "fa" else EN_OBJECTIVE_WORDS
    outcome_words = EN_OUTCOME_WORDS if lang == "en" else []
    req_words = FA_REQUIREMENT_WORDS if lang == "fa" else EN_REQUIREMENT_WORDS
    con_words = FA_CONSTRAINT_WORDS if lang == "fa" else EN_CONSTRAINT_WORDS
    ctx_words = FA_CONTEXT_WORDS if lang == "fa" else EN_CONTEXT_WORDS

    # Objective: first sentence containing objective words, else first sentence.
    objective = ""
    for s in sentences:
        if _contains_any(s, objective_words):
            objective = s
            break
    if not objective and sentences:
        objective = sentences[0]

    expected_outcome = ""
    for s in sentences:
        if _contains_any(s, outcome_words):
            expected_outcome = s
            break

    context = ""
    for s in sentences:
        if s == objective:
            continue  # do not echo the objective as background
        if _contains_any(s, ctx_words):
            context = s
            break

    requirements = _extract_bucket(sentences, req_words)
    constraints = _extract_bucket(sentences, con_words)
    # Deduplicate: a sentence already counted as a requirement should not
    # also appear as a constraint (keeps the prompt readable).
    constraints = [c for c in constraints if c not in requirements]
    preferences: List[str] = []  # rule-based cannot reliably detect preferences

    contradictions = _detect_contradictions(sentences)

    # Confirmed = explicitly stated requirements/constraints.
    confirmed = list(requirements) + list(constraints)
    assumed: List[str] = []

    intent = Intent(
        raw_text=text,
        language=lang,
        objective=objective,
        expected_outcome=expected_outcome,
        context=context,
        requirements=requirements,
        constraints=constraints,
        preferences=preferences,
        contradictions=contradictions,
        confirmed_requirements=confirmed,
        assumed_requirements=assumed,
    )

    missing = _detect_missing(intent)
    intent.missing_information = missing
    intent.is_sufficient = (mode == Mode.QUICK) or (len(missing) == 0)

    return intent
