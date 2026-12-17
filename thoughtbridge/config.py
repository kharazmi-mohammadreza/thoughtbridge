"""Configuration for ThoughtBridge.

All credentials come from environment variables only. Nothing is hardcoded.
If no external model is configured, Basic Mode is used and that is stated
explicitly in the UI — we never pretend a rule-based system understands.
"""

from __future__ import annotations

import os
import re
from typing import Tuple, Optional

LANG_PERSIAN_RE = re.compile(r"[\u0600-\u06FF]")


def detect_language(text: str) -> str:
    """'fa' when Persian characters are present, else 'en'."""
    return "fa" if LANG_PERSIAN_RE.search(text or "") else "en"


def get_mode() -> str:
    """Return operating mode: 'quick', 'deep' or 'auto'."""
    return os.environ.get("THOUGHTBRIDGE_MODE", "auto").lower()


def get_hf_settings() -> dict:
    """Read Hugging Face settings from env vars (never hardcoded)."""
    return {
        "token": os.environ.get("HF_API_TOKEN")
        or os.environ.get("THOUGHTBRIDGE_HF_TOKEN"),
        "model": os.environ.get(
            "THOUGHTBRIDGE_HF_MODEL",
            "HuggingFaceH4/zephyr-7b-beta",
        ),
        "base_url": os.environ.get(
            "THOUGHTBRIDGE_HF_BASE_URL",
            "https://api-inference.huggingface.co/models",
        ),
    }


def is_ai_mode_available() -> bool:
    """True only if an HF token is configured."""
    return bool(get_hf_settings().get("token"))
