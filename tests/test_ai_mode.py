"""Live AI-Mode check against the Hugging Face Inference API.

Security model:
- The token is read ONLY from the environment (HF_API_TOKEN or
  THOUGHTBRIDGE_HF_TOKEN). It is never hard-coded, written to a file,
  committed, or printed.
- The test is skipped (not failed) when no token is configured, so the
  suite stays green in credential-free CI.
- On a live call, only the provider/model and a short status are shown —
  the token value is never echoed.
"""

from __future__ import annotations

import os

import pytest

from thoughtbridge.ai.hf import HuggingFaceInference


def _token_from_env() -> str:
    return os.environ.get("HF_API_TOKEN") or os.environ.get("THOUGHTBRIDGE_HF_TOKEN") or ""


@pytest.mark.skipif(
    _token_from_env() == "",
    reason="HF_API_TOKEN / THOUGHTBRIDGE_HF_TOKEN not set (AI Mode live check skipped)",
)
def test_ai_mode_live_extract_intent() -> None:
    """Exercises the live intent-extraction call. Skipped without a token."""
    provider = HuggingFaceInference()
    assert provider.is_available(), "provider reports itself available when a token is set"

    result = provider.extract_intent(
        "Write a project proposal for a mobile app that helps students manage deadlines.",
        language="en",
    )
    # Never assert on or print the token; assert on call health.
    assert result.provider == "huggingface-inference"
    assert result.model == provider.model
    if result.error:
        pytest.fail(f"live intent extraction failed: {result.error}")
    assert result.text.strip(), "expected non-empty model output"
